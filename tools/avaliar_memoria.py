#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#
#  Este programa é um software livre: você pode redistribuí-lo e/ou
#  modificá-lo sob os termos da Licença Pública Geral GNU conforme
#  publicada pela Free Software Foundation, tanto a versão 3 da
#  Licença, como (a seu critério) qualquer versão posterior.
#
#  Este programa é distribuído na esperança de que possa ser útil,
#  mas SEM NENHUMA GARANTIA; sem uma garantia implícita de
#  ADEQUAÇÃO A QUALQUER MERCADO OU APLICAÇÃO EM PARTICULAR.
#  Veja a Licença Pública Geral GNU para mais detalhes.
#
#  Você deve ter recebido uma cópia da Licença Pública Geral GNU
#  junto com este programa. Se não, veja <https://www.gnu.org/licenses/>.

"""
Mede a memória das fotos conferidas (core/memoria_ia.py) simulando o uso do app.

As fotos são percorridas em ordem (data da foto, por padrão). Cada foto é identificada pelo BioCLIP
do app (LiteRT INT8 dinâmico) com a memória formada SÓ pelas fotos anteriores, e depois entra na
memória com a espécie correta, como se o usuário a tivesse conferido e gravado. Compara o top-1
sem memória (alfa = 0) com cada combinação de alfa e beta, separando:

  - "primeira foto da espécie": a memória não tem nenhuma foto dela (só pode atrapalhar);
  - "espécie já vista": a memória já tem pelo menos uma foto dela (onde se espera ganho).

Com --erro-usuario 0.05, 5% das conferências entram na memória com uma espécie errada (sorteada
entre as outras espécies da pasta), para medir quanto um erro confirmado contamina as fotos seguintes.

Uso (na pasta do iBirder, no ambiente conda "ibirder-teste"):
    python tools/avaliar_memoria.py "D:\\Fotos\\Aves gravadas pelo iBirder" --recursivo
    python tools/avaliar_memoria.py "D:\\Fotos" --csv especies.csv --ordem aleatoria --repeticoes 5
    python tools/avaliar_memoria.py "D:\\Fotos" --alfas 0 2.5 5 10 --betas 10 20 40 --erro-usuario 0.05

A espécie correta vem do --csv (colunas 'arquivo' e 'especie') ou do que o iBirder gravou na foto.
Saída: tools/relatorio_memoria.txt (nada sai do computador; nenhuma foto é alterada; a memória real
do app não é tocada).
"""

from __future__ import annotations

import argparse
import csv
import logging
import random
import sys
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from tools.avaliar_identificacao import (  # noqa: E402  (depois do sys.path)
    especie_canonica, ler_csv_verdade, listar_fotos, mcnemar_exato, verdade_gravada, wilson)

SAIDA_RELATORIO = RAIZ / "tools" / "relatorio_memoria.txt"
ALFAS = (0.0, 2.5, 5.0, 10.0, 20.0)
BETAS = (10.0, 20.0, 40.0)


@dataclass
class Foto:
    """Foto com espécie conhecida e o embedding do BioCLIP (calculado uma vez)."""
    nome: str
    caminho: str
    verdade: str
    data: float
    emb: np.ndarray


@dataclass
class Placar:
    """Acertos de top-1 de uma configuração, por grupo."""
    acertos: Dict[str, List[bool]] = field(default_factory=lambda: {"primeira": [], "vista": []})

    def total(self) -> List[bool]:
        return self.acertos["primeira"] + self.acertos["vista"]


# ------------------------------------------------------------------ fotos

def data_da_foto(caminho: Path) -> float:
    """DateTimeOriginal do EXIF (segundos), ou a data de modificação do arquivo."""
    try:
        from PIL import Image
        with Image.open(caminho) as img:
            exif = img.getexif()
            bruto = exif.get_ifd(0x8769).get(36867) or exif.get(306)
        if bruto:
            return datetime.strptime(str(bruto).strip()[:19], "%Y:%m:%d %H:%M:%S").timestamp()
    except Exception:
        pass
    return caminho.stat().st_mtime


def ordenar(fotos: List[Foto], ordem: str, semente: int) -> List[Foto]:
    if ordem == "data":
        return sorted(fotos, key=lambda f: (f.data, f.nome))
    if ordem == "nome":
        return sorted(fotos, key=lambda f: f.caminho)
    embaralhadas = list(fotos)
    random.Random(semente).shuffle(embaralhadas)
    return embaralhadas


# ------------------------------------------------------------------ simulação

def simular(fotos: Sequence[Foto], classificador, alfa: float, beta: float, so_brasil: bool,
            erro_usuario: float = 0.0, semente: int = 0) -> Placar:
    """
    Percorre ``fotos`` em ordem: identifica com a memória das anteriores e depois guarda a foto
    (com a espécie correta, ou uma errada na fração ``erro_usuario`` das vezes).
    """
    from core.memoria_ia import MemoriaIA
    sorteio = random.Random(semente)
    especies = sorted({f.verdade for f in fotos})
    placar = Placar()
    with tempfile.TemporaryDirectory() as pasta:
        memoria = MemoriaIA(Path(pasta) / "memoria.npz", "avaliacao")
        vistas = set()
        for foto in fotos:
            bonus = memoria.bonus(foto.emb, alfa, beta) if alfa > 0 else None
            ranking = classificador.ranking(foto.emb, so_brasil=so_brasil, bonus=bonus)
            grupo = "vista" if foto.verdade in vistas else "primeira"
            placar.acertos[grupo].append(bool(ranking) and ranking[0][0] == foto.verdade)
            confirmada = foto.verdade
            if erro_usuario > 0 and len(especies) > 1 and sorteio.random() < erro_usuario:
                confirmada = sorteio.choice([e for e in especies if e != foto.verdade])
            memoria.adicionar(foto.caminho, confirmada, foto.emb, salvar=False)
            vistas.add(foto.verdade)
    return placar


def _pct(acertos: Sequence[bool]) -> str:
    n = len(acertos)
    if not n:
        return "    -   "
    k = sum(acertos)
    baixo, alto = wilson(k, n)
    return f"{100 * k / n:5.1f}% ({100 * baixo:.0f}-{100 * alto:.0f})"


def _comparar(base: Sequence[bool], outro: Sequence[bool]) -> Tuple[int, int, float]:
    """(só a memória acertou, só sem memória acertou, valor-p de McNemar)."""
    ganhos = sum(1 for a, b in zip(base, outro) if b and not a)
    perdas = sum(1 for a, b in zip(base, outro) if a and not b)
    return ganhos, perdas, mcnemar_exato(ganhos, perdas)


def montar_relatorio(fotos: Sequence[Foto], resultados: Dict[Tuple[float, float], List[Placar]],
                     args, segundos: float) -> List[str]:
    especies = {f.verdade for f in fotos}
    base = resultados[(0.0, 0.0)]
    linhas = [
        "== Memória das fotos conferidas (core/memoria_ia.py) ==",
        f"Gerado em {datetime.now():%d/%m/%Y %H:%M}; {len(fotos)} fotos de {len(especies)} espécies; "
        f"ordem {args.ordem}" + (f" ({args.repeticoes} repetições)" if args.ordem == "aleatoria" else "")
        + f"; candidatas {'aves do Brasil' if args.so_brasil else 'todas as espécies'}; "
        f"erro do usuário simulado {100 * args.erro_usuario:.0f}%; {segundos:.0f} s.",
        "Top-1 com intervalo de Wilson 95%. 'Primeira' = a memória ainda não tinha a espécie; "
        "'Já vista' = tinha pelo menos uma foto dela.",
        "Ganhos/perdas = fotos que só a memória acertou / que só sem memória acertou (todas as "
        "repetições somadas); p de McNemar exato.",
        "",
        f"{'alfa':>5} {'beta':>5} | {'Total':>17} | {'Primeira':>17} | {'Já vista':>17} | "
        f"{'ganhos':>6} {'perdas':>6} {'p':>7}",
    ]
    total_base = [a for p in base for a in p.total()]
    melhor = None
    for (alfa, beta), placares in sorted(resultados.items()):
        total = [a for p in placares for a in p.total()]
        primeira = [a for p in placares for a in p.acertos["primeira"]]
        vista = [a for p in placares for a in p.acertos["vista"]]
        ganhos, perdas, valor_p = _comparar(total_base, total)
        rotulo = "sem memória" if alfa == 0 else ""
        linhas.append(f"{alfa:5.1f} {beta:5.1f} | {_pct(total):>17} | {_pct(primeira):>17} | {_pct(vista):>17} | "
                      f"{ganhos:6d} {perdas:6d} {valor_p:7.4f} {rotulo}")
        if alfa > 0:
            prim_base = [a for p in base for a in p.acertos["primeira"]]
            piora_primeira = (sum(prim_base) - sum(primeira)) / max(len(prim_base), 1)
            chave = (sum(total), -piora_primeira)
            if piora_primeira <= 0.02 and (melhor is None or chave > melhor[0]):
                melhor = (chave, alfa, beta, ganhos, perdas, valor_p)
    linhas.append("")
    if melhor:
        _, alfa, beta, ganhos, perdas, valor_p = melhor
        veredito = "ganho significativo (p < 0,05)" if valor_p < 0.05 and ganhos > perdas else \
            "sem diferença significativa"
        linhas += [f"Melhor combinação que piora no máximo 2 pontos as 'primeiras fotos': alfa {alfa:g}, "
                   f"beta {beta:g} ({ganhos} ganhos x {perdas} perdas, p = {valor_p:.4f}: {veredito}).",
                   "Para usar: \"ia_memoria_alfa\" e \"ia_memoria_beta\" no config.json; para virar o padrão do "
                   "app, mande este relatório."]
    else:
        linhas.append("Nenhuma combinação manteve as 'primeiras fotos' (piora acima de 2 pontos).")
    linhas += ["", "Espécies com mais fotos:"]
    contagem: Dict[str, int] = {}
    for f in fotos:
        contagem[f.verdade] = contagem.get(f.verdade, 0) + 1
    for especie, n in sorted(contagem.items(), key=lambda x: -x[1])[:15]:
        linhas.append(f"  {n:4d}  {especie}")
    return linhas


# ------------------------------------------------------------------ principal

def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Mede a memória das fotos conferidas simulando o uso do app.")
    parser.add_argument("pasta", type=Path, help="pasta com as fotos (JPG/PNG)")
    parser.add_argument("--csv", type=Path, help="planilha com as colunas 'arquivo' e 'especie'")
    parser.add_argument("--recursivo", action="store_true", help="incluir subpastas")
    parser.add_argument("--bioclip-litert", type=Path, default=None, metavar="PASTA",
                        help="pasta do BioCLIP LiteRT (padrão: a do app, assets/models/bioclip)")
    parser.add_argument("--ordem", choices=("data", "nome", "aleatoria"), default="data",
                        help="ordem em que as fotos são 'conferidas' (padrão: data da foto)")
    parser.add_argument("--repeticoes", type=int, default=3, help="sorteios com --ordem aleatoria")
    parser.add_argument("--alfas", type=float, nargs="+", default=list(ALFAS))
    parser.add_argument("--betas", type=float, nargs="+", default=list(BETAS))
    parser.add_argument("--erro-usuario", type=float, default=0.0,
                        help="fração das conferências gravadas com espécie errada (0-1)")
    parser.add_argument("--mundo", dest="so_brasil", action="store_false",
                        help="candidatas: todas as espécies do catálogo (padrão: aves do Brasil)")
    parser.add_argument("--limite", type=int, default=0, help="só as N primeiras fotos (teste rápido)")
    parser.add_argument("--threads", type=int, default=None)
    parser.add_argument("--relatorio", type=Path, default=SAIDA_RELATORIO)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    if not args.pasta.is_dir():
        logging.error(f"Pasta não encontrada: {args.pasta}")
        return 2
    if not 0 <= args.erro_usuario < 1:
        logging.error("--erro-usuario deve estar entre 0 e 1.")
        return 2
    try:
        verdades_csv = ler_csv_verdade(args.csv) if args.csv else None
    except (OSError, ValueError, csv.Error) as e:
        logging.error(f"Não foi possível ler a planilha: {e}")
        return 2

    from modules.step1_identity.bioclip import ClassificadorBioclip
    from modules.step1_identity.id_worker import tflite
    from modules.step1_identity.preprocessamento import abrir_reduzida, esticar
    if tflite is None:
        logging.error("LiteRT (ai-edge-litert) não está instalado neste ambiente.")
        return 2
    pasta_modelo = args.bioclip_litert
    if pasta_modelo is None:
        from core.model_manager import ModelManager
        gerente = ModelManager()
        if not gerente.check_resources():
            logging.info("Baixando o modelo do app (~90 MB, só na 1ª vez)...")
            if not gerente.download_resources(callback=logging.info):
                logging.error("Falha ao baixar o modelo.")
                return 2
        pasta_modelo = gerente.bioclip_dir
    try:
        classificador = ClassificadorBioclip(pasta_modelo, tflite.Interpreter, args.threads)
    except Exception as e:
        logging.error(f"Falha ao carregar o BioCLIP de {pasta_modelo}: {e}")
        return 2

    caminhos = listar_fotos(args.pasta, args.recursivo)
    if args.limite:
        caminhos = caminhos[:args.limite]
    inicio = time.time()
    fotos: List[Foto] = []
    sem_especie = erros = fora_catalogo = 0
    for i, caminho in enumerate(caminhos, 1):
        bruto = verdades_csv.get(caminho.name.lower()) if verdades_csv is not None else verdade_gravada(caminho)
        verdade = especie_canonica(bruto) if bruto else None
        if not verdade:
            sem_especie += 1
            continue
        if classificador.indice_da_especie(verdade) is None:
            fora_catalogo += 1
            continue
        try:
            entrada = ClassificadorBioclip.preparar(esticar(abrir_reduzida(caminho), 224, 224))
            fotos.append(Foto(caminho.name, str(caminho), verdade, data_da_foto(caminho), classificador.embedding(entrada)))
        except Exception as e:
            erros += 1
            logging.warning(f"  {caminho.name}: {e}")
        if i % 50 == 0 or i == len(caminhos):
            logging.info(f"  {i}/{len(caminhos)} fotos ({time.time() - inicio:.0f} s)")
    logging.info(f"{len(fotos)} fotos úteis; sem espécie conhecida {sem_especie}, fora do catálogo "
                 f"{fora_catalogo}, erro de leitura {erros}.")
    if len({f.verdade for f in fotos}) < 2 or len(fotos) < 10:
        logging.error("São precisas pelo menos 10 fotos de 2 espécies. Use --csv ou fotos gravadas pelo iBirder.")
        return 1

    repeticoes = args.repeticoes if args.ordem == "aleatoria" else 1
    ordens = [ordenar(fotos, args.ordem, semente) for semente in range(repeticoes)]
    combinacoes = [(0.0, 0.0)] + [(a, b) for a in args.alfas if a > 0 for b in args.betas]
    resultados: Dict[Tuple[float, float], List[Placar]] = {}
    for alfa, beta in combinacoes:
        resultados[(alfa, beta)] = [simular(ordem, classificador, alfa, beta, args.so_brasil,
                                            args.erro_usuario, semente) for semente, ordem in enumerate(ordens)]
        logging.info(f"  alfa {alfa:g}, beta {beta:g}: pronto")

    linhas = montar_relatorio(fotos, resultados, args, time.time() - inicio)
    linhas.insert(2, f"Descartadas: sem espécie conhecida {sem_especie}, fora do catálogo {fora_catalogo}, "
                     f"erro de leitura {erros}.")
    args.relatorio.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))
    logging.info(f"Relatório: {args.relatorio}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

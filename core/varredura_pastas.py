#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Varredura de pastas: quais subpastas têm fotos ainda não processadas pelo iBirder, e quantas.

A pessoa indica uma pasta (o acervo inteiro, um cartão de memória, uma viagem); a varredura
percorre todas as subpastas e conta, em cada uma, as fotos JPG/PNG (os mesmos formatos da fila,
`core.fila_fotos.EXTENSOES`) e quantas delas ainda não têm o registro do iBirder.

Critério de "processada": o mesmo da fila de fotos ("✓ Já tinha registro"), isto é,
`registro_ibirder.ler_registro(foto)` não é None (palavras-chave "iBirder|..." no XMP ou o
comentário EXIF "Registrado via iBirder", gravados ao usar "Gravar Dados na Fotografia").
Foto que o Pillow não consegue abrir também conta como nova: não há como saber se foi gravada.

Só lê metadados (nada é identificado nem alterado), uma foto por vez: não é operação em lote
de identificação. Funções sem Qt, para teste e reuso; o diálogo roda `varrer` numa QThread.
"""

from __future__ import annotations

import logging
import os
import re
import stat
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator, Optional

from core.fila_fotos import EXTENSOES

# Pastas de sistema ou de programas que nunca têm fotos da pessoa (comparação sem caixa)
PASTAS_IGNORADAS = frozenset({
    "system volume information", "$recycle.bin", "recycler", "__pycache__", "node_modules",
})

# Atributos do Windows para pastas ocultas e de sistema (os.stat_result.st_file_attributes)
_OCULTA_OU_SISTEMA = getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 2) | getattr(stat, "FILE_ATTRIBUTE_SYSTEM", 4)

LeitorRegistro = Callable[[Path], Optional[dict]]


@dataclass
class ResultadoPasta:
    """Contagem de uma pasta (sem as subpastas dela) que tem pelo menos uma foto."""

    caminho: Path
    relativo: str            # caminho a partir da pasta escolhida ("." para ela mesma)
    total: int               # fotos JPG/PNG na pasta
    novas: int               # fotos sem registro do iBirder

    @property
    def processadas(self) -> int:
        return self.total - self.novas


@dataclass
class ResultadoVarredura:
    """Resultado completo (ou parcial, se cancelada) de uma varredura."""

    raiz: Path
    pastas: list[ResultadoPasta] = field(default_factory=list)   # só as que têm fotos
    inacessiveis: list[tuple[Path, str]] = field(default_factory=list)  # (pasta, motivo)
    pastas_visitadas: int = 0
    cancelada: bool = False
    segundos: float = 0.0

    @property
    def total_fotos(self) -> int:
        return sum(p.total for p in self.pastas)

    @property
    def total_novas(self) -> int:
        return sum(p.novas for p in self.pastas)

    @property
    def pastas_com_novas(self) -> list[ResultadoPasta]:
        return [p for p in self.pastas if p.novas]


def _ordem_natural(nome: str) -> list:
    """'Dia 2' antes de 'Dia 10', sem diferença de maiúsculas."""
    return [int(parte) if parte.isdigit() else parte for parte in re.split(r"(\d+)", nome.lower())]


def pasta_ignorada(entrada: os.DirEntry) -> bool:
    """Pastas ocultas ou de sistema: começam com '.', estão em PASTAS_IGNORADAS ou têm o atributo oculto/sistema."""
    nome = entrada.name
    if nome.startswith(".") or nome.lower() in PASTAS_IGNORADAS:
        return True
    try:
        atributos = getattr(entrada.stat(follow_symlinks=False), "st_file_attributes", 0)
    except OSError:
        return False
    return bool(atributos & _OCULTA_OU_SISTEMA)


def _ler_pasta(pasta: Path) -> tuple[list[Path], list[Path]]:
    """(fotos, subpastas) de uma pasta, em ordem natural. Atalhos/links de pasta não são seguidos (evita ciclos)."""
    fotos: list[Path] = []
    subpastas: list[Path] = []
    with os.scandir(pasta) as entradas:
        for entrada in entradas:
            try:
                if entrada.is_dir(follow_symlinks=False):
                    # Junção do Windows (is_junction, Python 3.12+) também é um atalho de pasta
                    juncao = getattr(entrada, "is_junction", lambda: False)()
                    if not juncao and not pasta_ignorada(entrada):
                        subpastas.append(Path(entrada.path))
                elif entrada.is_file() and os.path.splitext(entrada.name)[1].lower() in EXTENSOES:
                    fotos.append(Path(entrada.path))
            except OSError as e:  # entrada que some ou não deixa ler os atributos
                logging.debug(f"Varredura: ignorando {entrada.path}: {e}")
    fotos.sort(key=lambda c: _ordem_natural(c.name))
    subpastas.sort(key=lambda c: _ordem_natural(c.name))
    return fotos, subpastas


def caminho_relativo(caminho: Path, raiz: Path) -> str:
    """Caminho a partir da raiz ('.' para a própria raiz)."""
    try:
        rel = caminho.relative_to(raiz)
    except ValueError:
        return str(caminho)
    return "." if str(rel) == "." else str(rel)


def _leitor_padrao() -> LeitorRegistro:
    from modules.step6_persistence.registro_ibirder import ler_registro
    return ler_registro


def foto_processada(caminho: Path, ler_registro: Optional[LeitorRegistro] = None) -> bool:
    """True quando a foto tem o registro do iBirder (mesmo critério da fila de fotos)."""
    leitor = ler_registro or _leitor_padrao()
    try:
        return leitor(caminho) is not None
    except Exception as e:  # o leitor padrão já trata erros; isto protege leitores de teste/futuros
        logging.debug(f"Varredura: não foi possível ler o registro de {caminho}: {e}")
        return False


def iterar_pastas(raiz: Path, cancelado: Callable[[], bool] = lambda: False,
                  ao_erro: Optional[Callable[[Path, str], None]] = None) -> Iterator[tuple[Path, list[Path]]]:
    """
    Percorre a raiz e as subpastas em profundidade (ordem natural, pasta antes das filhas),
    entregando (pasta, fotos da pasta). Pasta ilegível vai para `ao_erro(pasta, motivo)` e a
    varredura continua nas outras. Para assim que `cancelado()` for verdadeiro.
    """
    pilha: list[Path] = [Path(raiz)]
    while pilha:
        if cancelado():
            return
        pasta = pilha.pop()
        try:
            fotos, subpastas = _ler_pasta(pasta)
        except OSError as e:
            motivo = e.strerror or e.__class__.__name__
            logging.warning(f"Varredura: pasta inacessível {pasta}: {motivo}")
            if ao_erro:
                ao_erro(pasta, motivo)
            continue
        # Pilha: as subpastas entram ao contrário para sair na ordem natural
        pilha.extend(reversed(subpastas))
        yield pasta, fotos


def varrer(raiz: Path | str,
           ler_registro: Optional[LeitorRegistro] = None,
           cancelado: Callable[[], bool] = lambda: False,
           ao_progresso: Optional[Callable[[int, int, Path], None]] = None,
           ao_encontrar: Optional[Callable[[ResultadoPasta], None]] = None,
           intervalo_progresso: float = 0.1) -> ResultadoVarredura:
    """
    Varre `raiz` e todas as subpastas.

    - `ler_registro(foto)`: devolve None para foto sem registro do iBirder (padrão: o leitor
      do app, `registro_ibirder.ler_registro`).
    - `cancelado()`: consultado entre as fotos; quando verdadeiro, devolve o resultado parcial
      com `cancelada=True`.
    - `ao_progresso(pastas_visitadas, fotos_lidas, pasta_atual)`: no máximo a cada
      `intervalo_progresso` segundos (e sempre ao entrar numa pasta nova com fotos).
    - `ao_encontrar(resultado_pasta)`: cada pasta com fotos, assim que termina de ser contada.

    Levanta FileNotFoundError / NotADirectoryError se a raiz não existir ou não for pasta.
    """
    raiz = Path(raiz)
    if not raiz.exists():
        raise FileNotFoundError(f"A pasta não existe: {raiz}")
    if not raiz.is_dir():
        raise NotADirectoryError(f"Não é uma pasta: {raiz}")

    leitor = ler_registro or _leitor_padrao()
    resultado = ResultadoVarredura(raiz=raiz)
    inicio = time.monotonic()
    ultimo_aviso = 0.0
    fotos_lidas = 0

    def avisar(pasta: Path, forcar: bool = False) -> None:
        nonlocal ultimo_aviso
        if ao_progresso is None:
            return
        agora = time.monotonic()
        if forcar or agora - ultimo_aviso >= intervalo_progresso:
            ultimo_aviso = agora
            ao_progresso(resultado.pastas_visitadas, fotos_lidas, pasta)

    logging.info(f"Varredura de pastas iniciada: {raiz}")
    for pasta, fotos in iterar_pastas(raiz, cancelado, lambda p, m: resultado.inacessiveis.append((p, m))):
        resultado.pastas_visitadas += 1
        avisar(pasta, forcar=bool(fotos))
        if not fotos:
            continue
        novas = 0
        for foto in fotos:
            if cancelado():
                resultado.cancelada = True
                break
            if not foto_processada(foto, leitor):
                novas += 1
            fotos_lidas += 1
            avisar(pasta)
        if resultado.cancelada:
            break  # a pasta pela metade não entra (a contagem estaria errada)
        item = ResultadoPasta(caminho=pasta, relativo=caminho_relativo(pasta, raiz), total=len(fotos), novas=novas)
        resultado.pastas.append(item)
        if ao_encontrar:
            ao_encontrar(item)
    else:
        resultado.cancelada = cancelado()

    resultado.segundos = time.monotonic() - inicio
    logging.info(
        f"Varredura de pastas {'cancelada' if resultado.cancelada else 'concluída'}: "
        f"{resultado.pastas_visitadas} pastas visitadas, {len(resultado.pastas)} com fotos, "
        f"{resultado.total_novas} de {resultado.total_fotos} fotos novas, "
        f"{len(resultado.inacessiveis)} inacessíveis, {resultado.segundos:.1f} s")
    return resultado


def formatar_numero(n: int) -> str:
    """1234 -> '1.234' (separador de milhar do português)."""
    return f"{n:,}".replace(",", ".")


def resumo(resultado: ResultadoVarredura) -> str:
    """Frase final para a interface."""
    n = formatar_numero
    if not resultado.pastas:
        texto = "Nenhuma foto JPG ou PNG encontrada nesta pasta e nas subpastas."
    elif not resultado.total_novas:
        texto = (f"Todas as {n(resultado.total_fotos)} fotos já foram processadas pelo iBirder "
                 f"({n(len(resultado.pastas))} {'pasta' if len(resultado.pastas) == 1 else 'pastas'}).")
    else:
        com_novas = len(resultado.pastas_com_novas)
        texto = (f"{n(resultado.total_novas)} {'foto nova' if resultado.total_novas == 1 else 'fotos novas'} "
                 f"em {n(com_novas)} {'pasta' if com_novas == 1 else 'pastas'} "
                 f"(de {n(resultado.total_fotos)} fotos em {n(len(resultado.pastas))} "
                 f"{'pasta' if len(resultado.pastas) == 1 else 'pastas'}).")
    if resultado.inacessiveis:
        k = len(resultado.inacessiveis)
        texto += f" {n(k)} {'pasta não pôde ser lida' if k == 1 else 'pastas não puderam ser lidas'}."
    if resultado.cancelada:
        texto = "Busca interrompida. Parcial: " + texto
    return texto

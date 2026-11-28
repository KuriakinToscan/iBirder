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
Memória das fotos conferidas (aprendizado com o uso, sem treinar a rede).

Cada foto gravada com uma espécie confirmada pelo usuário deixa aqui o embedding de imagem do
BioCLIP (512 números, ~1 KB em FP16) e o nome científico. Na identificação seguinte, a semelhança da
foto nova com as fotos já confirmadas soma um bônus aos logits de texto da espécie correspondente
(adaptador de cache sem treino, no estilo do Tip-Adapter, Zhang et al., 2022):

    logit(espécie) = escala x cos(foto, texto) + alfa x max_j exp(-beta x (1 - cos(foto, foto_j)))

com j percorrendo as fotos confirmadas daquela espécie. O máximo (e não a soma) evita que uma espécie
muito fotografada ganhe só por ter muitas fotos; o teto por espécie (``MAXIMO_POR_ESPECIE``) limita o
arquivo e o viés. ``alfa`` e ``beta`` são PROVISÓRIOS: calibrar com ``tools/avaliar_memoria.py``.

Tudo fica no computador do usuário (``BASE_DIR/memoria_ia.npz``); nada é enviado. O arquivo vale
para um modelo só: com outra Release de modelo (outros embeddings) a memória antiga é guardada à
parte e a nova começa vazia.

Sem Qt: usado pelo id_worker (thread da identificação) e pela janela (gravação, Configurações).
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

NOME_ARQUIVO = "memoria_ia.npz"
# Parâmetros PROVISÓRIOS do bônus (config.json: "ia_memoria_alfa", "ia_memoria_beta")
ALFA_PADRAO = 5.0
BETA_PADRAO = 20.0
MAXIMO_POR_ESPECIE = 50     # fotos mais recentes guardadas por espécie
MAXIMO_TOTAL = 20000        # ~20 MB em FP16 no pior caso
MAXIMO_CACHE = 64           # embeddings das últimas fotos identificadas, à espera da gravação


def _chave(caminho) -> str:
    """Caminho normalizado para comparar (Windows não diferencia maiúsculas)."""
    return os.path.normcase(os.path.abspath(str(caminho)))


class MemoriaIA:
    """
    Embeddings das fotos confirmadas pelo usuário, por espécie. Thread-safe (uma trava interna).

    ``modelo`` identifica os embeddings (Release do modelo); um arquivo de outro modelo não é usado.
    """

    def __init__(self, caminho: Path, modelo: str):
        self.caminho = Path(caminho)
        self.modelo = modelo
        self._trava = threading.RLock()
        self._emb = np.zeros((0, 0), dtype=np.float16)
        self._especies: List[str] = []
        self._fotos: List[str] = []
        self._datas: List[float] = []
        self._carregar()

    # ------------------------------------------------------------------ arquivo

    def _carregar(self) -> None:
        if not self.caminho.is_file():
            return
        try:
            with np.load(self.caminho, allow_pickle=False) as dados:
                modelo = str(dados["modelo"])
                emb = dados["embeddings"].astype(np.float16)
                especies = [str(e) for e in dados["especies"]]
                fotos = [str(f) for f in dados["fotos"]]
                datas = [float(d) for d in dados["datas"]]
        except Exception as e:
            logging.error(f"Memória da IA ilegível ({self.caminho.name}): {e}. Começando vazia.")
            self._guardar_a_parte("corrompida")
            return
        if modelo != self.modelo:
            logging.warning(f"Memória da IA é do modelo '{modelo}' e o atual é '{self.modelo}': "
                            "guardada à parte, começando vazia.")
            self._guardar_a_parte(f"modelo-{modelo}")
            return
        if not (len(emb) == len(especies) == len(fotos) == len(datas)):
            logging.error("Memória da IA com tamanhos inconsistentes. Começando vazia.")
            self._guardar_a_parte("corrompida")
            return
        self._emb, self._especies, self._fotos, self._datas = emb, especies, fotos, datas
        logging.info(f"Memória da IA: {len(self._especies)} foto(s) de {len(set(especies))} espécie(s).")

    def _guardar_a_parte(self, sufixo: str) -> None:
        destino = self.caminho.with_name(f"{self.caminho.stem}.{sufixo}{self.caminho.suffix}")
        try:
            os.replace(self.caminho, destino)
        except OSError as e:
            logging.warning(f"Não foi possível guardar a memória antiga em {destino.name}: {e}")

    def _salvar(self) -> None:
        """Gravação atômica (arquivo temporário + os.replace)."""
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        temporario = self.caminho.with_name(self.caminho.name + ".tmp")
        try:
            with open(temporario, "wb") as f:
                np.savez(f, modelo=np.array(self.modelo), embeddings=self._emb,
                         especies=np.array(self._especies, dtype=str),
                         fotos=np.array(self._fotos, dtype=str),
                         datas=np.array(self._datas, dtype=np.float64))
            os.replace(temporario, self.caminho)
        except OSError as e:
            logging.error(f"Falha ao salvar a memória da IA: {e}")
            try:
                temporario.unlink()
            except OSError:
                pass

    # ------------------------------------------------------------------ consulta

    def __len__(self) -> int:
        with self._trava:
            return len(self._especies)

    def contagem(self) -> Dict[str, int]:
        """{espécie: fotos guardadas}."""
        with self._trava:
            saida: Dict[str, int] = {}
            for especie in self._especies:
                saida[especie] = saida.get(especie, 0) + 1
            return saida

    def bonus(self, emb: np.ndarray, alfa: float = ALFA_PADRAO, beta: float = BETA_PADRAO) -> Dict[str, float]:
        """
        {espécie: bônus em logits} para a foto de embedding ``emb`` (norma 1): ``alfa`` vezes a maior
        afinidade exp(-beta (1 - cos)) com as fotos confirmadas daquela espécie. Vazio sem memória.
        """
        with self._trava:
            if not self._especies or alfa <= 0:
                return {}
            semelhanca = self._emb.astype(np.float32) @ np.asarray(emb, dtype=np.float32).reshape(-1)
            afinidade = np.exp(-beta * (1.0 - np.clip(semelhanca, -1.0, 1.0)))
            saida: Dict[str, float] = {}
            for especie, valor in zip(self._especies, afinidade):
                if valor > saida.get(especie, -1.0):
                    saida[especie] = float(valor)
            return {especie: alfa * valor for especie, valor in saida.items()}

    def mais_parecida(self, emb: np.ndarray) -> Optional[Tuple[str, float, str]]:
        """(espécie, cosseno, foto) da foto confirmada mais parecida, ou None (para o log)."""
        with self._trava:
            if not self._especies:
                return None
            semelhanca = self._emb.astype(np.float32) @ np.asarray(emb, dtype=np.float32).reshape(-1)
            i = int(np.argmax(semelhanca))
            return self._especies[i], float(semelhanca[i]), self._fotos[i]

    # ------------------------------------------------------------------ alteração

    def adicionar(self, foto, especie: str, emb: np.ndarray, salvar: bool = True) -> None:
        """
        Guarda a foto confirmada. A mesma foto gravada de novo troca o registro anterior (outra espécie
        ou nome novo). Acima de ``MAXIMO_POR_ESPECIE`` sai a foto mais antiga daquela espécie.
        """
        emb = np.asarray(emb, dtype=np.float32).reshape(-1)
        norma = float(np.linalg.norm(emb))
        if not especie or norma <= 0 or not np.isfinite(norma):
            raise ValueError("Espécie vazia ou embedding inválido.")
        emb16 = (emb / norma).astype(np.float16)
        with self._trava:
            if self._emb.size and self._emb.shape[1] != emb16.shape[0]:
                raise ValueError(f"Embedding de {emb16.shape[0]} posições; a memória usa {self._emb.shape[1]}.")
            self._remover_indices({i for i, f in enumerate(self._fotos) if f == _chave(foto)})
            mesmas = [i for i, e in enumerate(self._especies) if e == especie]
            if len(mesmas) >= MAXIMO_POR_ESPECIE:
                antigas = sorted(mesmas, key=lambda i: self._datas[i])[:len(mesmas) - MAXIMO_POR_ESPECIE + 1]
                self._remover_indices(set(antigas))
            if len(self._especies) >= MAXIMO_TOTAL:
                self._remover_indices({int(np.argmin(self._datas))})
            linha = emb16.reshape(1, -1)
            self._emb = linha if not self._emb.size else np.vstack([self._emb, linha])
            self._especies.append(especie)
            self._fotos.append(_chave(foto))
            self._datas.append(time.time())
            if salvar:
                self._salvar()

    def _remover_indices(self, indices) -> None:
        if not indices:
            return
        manter = [i for i in range(len(self._especies)) if i not in indices]
        self._emb = self._emb[manter] if manter else np.zeros((0, 0), dtype=np.float16)
        self._especies = [self._especies[i] for i in manter]
        self._fotos = [self._fotos[i] for i in manter]
        self._datas = [self._datas[i] for i in manter]

    def remover_especie(self, especie: str) -> int:
        """Esquece as fotos de uma espécie; devolve quantas saíram."""
        with self._trava:
            indices = {i for i, e in enumerate(self._especies) if e == especie}
            self._remover_indices(indices)
            if indices:
                self._salvar()
            return len(indices)

    def remover_foto(self, foto) -> bool:
        """Esquece uma foto (ex.: gravada de novo como gênero, sem espécie)."""
        with self._trava:
            indices = {i for i, f in enumerate(self._fotos) if f == _chave(foto)}
            self._remover_indices(indices)
            if indices:
                self._salvar()
            return bool(indices)

    def zerar(self) -> None:
        """Apaga toda a memória (o arquivo também)."""
        with self._trava:
            self._remover_indices(set(range(len(self._especies))))
            try:
                self.caminho.unlink()
            except FileNotFoundError:
                pass
            except OSError as e:
                logging.error(f"Não foi possível apagar {self.caminho}: {e}")
                self._salvar()
            logging.info("Memória da IA zerada.")


# ---------------------------------------------------------------------- embeddings à espera da gravação

_cache: "OrderedDict[str, np.ndarray]" = OrderedDict()
_trava_cache = threading.Lock()


def lembrar_embedding(foto, emb: np.ndarray) -> None:
    """Guarda (em RAM) o embedding da foto recém-identificada, para quando ela for gravada."""
    with _trava_cache:
        chave = _chave(foto)
        _cache[chave] = np.asarray(emb, dtype=np.float32).reshape(-1).copy()
        _cache.move_to_end(chave)
        while len(_cache) > MAXIMO_CACHE:
            _cache.popitem(last=False)


def embedding_da_foto(foto) -> Optional[np.ndarray]:
    with _trava_cache:
        return _cache.get(_chave(foto))


# ---------------------------------------------------------------------- instância do app

_memoria: Optional[MemoriaIA] = None
_trava_memoria = threading.Lock()


def modelo_atual() -> str:
    """Identificador dos embeddings: a Release do modelo no manifesto (assets/models/bioclip_modelo.json)."""
    try:
        from core.model_manager import ModelManager
        return str(ModelManager().manifesto().get("release") or "desconhecido")
    except Exception as e:
        logging.warning(f"Manifesto do modelo ilegível para a memória da IA: {e}")
        return "desconhecido"


def memoria_padrao() -> MemoriaIA:
    """A memória do usuário (``BASE_DIR/memoria_ia.npz``), carregada uma vez."""
    global _memoria
    with _trava_memoria:
        if _memoria is None:
            from core.paths import BASE_DIR
            _memoria = MemoriaIA(Path(BASE_DIR) / NOME_ARQUIVO, modelo_atual())
        return _memoria


def parametros_do_config(config: dict) -> Tuple[bool, float, float]:
    """(ligada, alfa, beta) do config.json, com os padrões se faltar ou estiver ilegível."""
    ligada = bool(config.get("ia_memoria", True))
    try:
        alfa = float(config.get("ia_memoria_alfa", ALFA_PADRAO))
        beta = float(config.get("ia_memoria_beta", BETA_PADRAO))
    except (TypeError, ValueError):
        logging.warning("ia_memoria_alfa/ia_memoria_beta inválidos no config.json; usando os padrões.")
        alfa, beta = ALFA_PADRAO, BETA_PADRAO
    if not (np.isfinite(alfa) and np.isfinite(beta)) or alfa < 0 or beta <= 0:
        alfa, beta = ALFA_PADRAO, BETA_PADRAO
    return ligada, alfa, beta


def registrar_gravacao(foto_identificada, foto_final, dados: dict, config: Optional[dict] = None) -> bool:
    """
    Depois de gravar a foto: guarda o embedding com a espécie confirmada. Só espécie (gênero, família
    ou ordem não entram) e só com a memória ligada. Gravada sem espécie, a foto sai da memória.
    ``foto_identificada`` é o caminho antes de renomear (onde o embedding foi lembrado).
    True se guardou.
    """
    if config is None:
        from core.config import carregar_config
        config = carregar_config()
    ligada, _, _ = parametros_do_config(config)
    if not ligada:
        return False
    from modules.step1_identity.hierarquia import rank_por_nome
    nome = (dados.get("nome_cientifico") or "").strip()
    rank = dados.get("rank") or (rank_por_nome(nome) if nome else "")
    memoria = memoria_padrao()
    if not nome or rank != "especie" or len(nome.split()) < 2:
        if memoria.remover_foto(foto_identificada) or memoria.remover_foto(foto_final):
            logging.info("Memória da IA: foto gravada sem espécie saiu da memória.")
        return False
    emb = embedding_da_foto(foto_identificada)
    if emb is None:
        emb = embedding_da_foto(foto_final)
    if emb is None:
        logging.info("Memória da IA: sem o embedding desta foto (não passou pela IA local); não guardada.")
        return False
    especie = " ".join(nome.split()[:2])
    try:
        memoria.remover_foto(foto_identificada)
        memoria.adicionar(foto_final, especie, emb)
    except (ValueError, OSError) as e:
        logging.error(f"Memória da IA: não foi possível guardar a foto: {e}")
        return False
    logging.info(f"Memória da IA: {especie} guardada ({len(memoria)} foto(s) no total).")
    return True

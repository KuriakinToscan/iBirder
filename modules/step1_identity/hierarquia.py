#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Identificação ao menor táxon possível: espécie, senão gênero, senão família, senão ordem.

A IA local dá uma probabilidade por espécie. A probabilidade de um gênero (ou família, ou ordem) é
a soma das probabilidades das espécies candidatas que pertencem a ele. Quando nenhuma espécie
atinge o limiar, mas o gênero atinge, a identificação honesta é "Gênero sp.".

A taxonomia vem do assets/ebird_taxonomy.csv (já embarcado): gênero = 1ª palavra do nome científico;
família e ordem pelas colunas do eBird. Espécie fora do eBird (sinônimo da lista do Brasil) herda a
família e a ordem mais comuns do seu gênero no eBird.

Temperatura: a escala do softmax do BioCLIP não foi calibrada para as nossas fotos. ``reescalar``
aplica p^(1/T), renormalizado (exatamente o softmax com os logits divididos por T). T > 1 achata a
distribuição (mais massa para os gêneros grandes); T < 1 deixa mais pontuda.

Funções puras (sem Qt), usadas pelo id_worker (decisão do app) e pelo tools/avaliar_identificacao.py
(medição e calibração dos limiares).

LIMIARES PROVISÓRIOS (28/11/2026): ``LIMIARES_PADRAO`` e ``TEMPERATURA_PADRAO`` ainda não foram medidos
com fotos reais. Valem até a avaliação no ibirder-teste (seção "Menor táxon possível" do relatório);
depois, troque aqui ou no config.json ("ia_limiares_rank", "ia_temperatura").
"""

import csv
import logging
import threading
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np

RANKS = ("especie", "genero", "familia", "ordem")
RANKS_ACIMA = RANKS[1:]
NOMES_RANK = {"especie": "espécie", "genero": "gênero", "familia": "família", "ordem": "ordem"}
# Rank no iNaturalist (API v1) e no Darwin Core (taxonRank)
RANK_INAT = {"especie": "species", "genero": "genus", "familia": "family", "ordem": "order"}
RANK_DE_INAT = {v: k for k, v in RANK_INAT.items()}

# PROVISÓRIOS: escolhidos sem medição (alvo de 90% de acerto em cada nível, como na espécie).
# Substituir pelos limiares da cascata do tools/avaliar_identificacao.py.
LIMIARES_PADRAO = {"especie": 0.90, "genero": 0.90, "familia": 0.90, "ordem": 0.95}
TEMPERATURA_PADRAO = 1.0


def rank_por_nome(nome: str) -> str:
    """
    Rank de um nome de ave pela forma: binômio = espécie; '-idae' = família; '-iformes' = ordem;
    uma palavra só = gênero. Vale para Aves (todas as famílias terminam em -idae e as ordens em -iformes).
    """
    partes = (nome or "").split()
    if len(partes) >= 2 and partes[1].lower() not in ("sp", "sp."):
        return "especie"
    palavra = partes[0].lower() if partes else ""
    if palavra.endswith("idae"):
        return "familia"
    if palavra.endswith("iformes"):
        return "ordem"
    return "genero"


def nome_do_taxon(nome: str) -> str:
    """'Sporophila sp.' -> 'Sporophila'; espécie fica com gênero + epíteto."""
    partes = (nome or "").split()
    if len(partes) >= 2 and partes[1].lower() in ("sp", "sp."):
        return partes[0].capitalize()
    if rank_por_nome(nome) == "especie":
        return f"{partes[0].capitalize()} {partes[1].lower()}"
    return partes[0].capitalize() if partes else ""


def rotulo_taxon(nome: str, rank: Optional[str] = None) -> str:
    """Como mostrar o táxon: 'Sporophila sp.', 'Thraupidae (família)', 'Passeriformes (ordem)'."""
    rank = rank or rank_por_nome(nome)
    if rank == "genero":
        return f"{nome} sp."
    if rank in ("familia", "ordem"):
        return f"{nome} ({NOMES_RANK[rank]})"
    return nome


def _chave_especie(nome: str) -> str:
    """'Turdus rufiventris juensis' -> 'turdus rufiventris'."""
    return " ".join((nome or "").lower().split()[:2])


def _genero(nome: str) -> Optional[str]:
    partes = (nome or "").split()
    return partes[0].capitalize() if partes else None


class Taxonomia:
    """Espécie -> gênero, família e ordem, com códigos inteiros por rank para somar rápido (numpy)."""

    def __init__(self, linhas: Iterable[Tuple[str, str, str]]):
        """``linhas``: (nome científico, família, ordem), como no eBird."""
        self._por_especie: Dict[str, Tuple[str, Optional[str], Optional[str]]] = {}
        familias_do_genero: Dict[str, Counter] = defaultdict(Counter)
        for cientifico, familia, ordem in linhas:
            chave = _chave_especie(cientifico)
            genero = _genero(cientifico)
            if not chave or not genero or chave in self._por_especie:
                continue
            familia = (familia or "").strip() or None
            ordem = (ordem or "").strip() or None
            self._por_especie[chave] = (genero, familia, ordem)
            if familia:
                familias_do_genero[genero][(familia, ordem)] += 1
        self._por_genero = {g: c.most_common(1)[0][0] for g, c in familias_do_genero.items()}
        ordens_da_familia: Dict[str, Counter] = defaultdict(Counter)
        for familia, ordem in self._por_genero.values():
            if ordem:
                ordens_da_familia[familia][ordem] += 1
        self._por_familia = {f: c.most_common(1)[0][0] for f, c in ordens_da_familia.items()}
        # Códigos por rank (0, 1, 2...) e cache nome da espécie -> linha de códigos
        self._codigos: Dict[str, Dict[str, int]] = {rank: {} for rank in RANKS_ACIMA}
        self._nomes: Dict[str, List[str]] = {rank: [] for rank in RANKS_ACIMA}
        self._linha_cache: Dict[str, Tuple[int, int, int]] = {}

    @classmethod
    def do_csv(cls, caminho: Path) -> "Taxonomia":
        """Lê o CSV do eBird (colunas scientific_name, family, order)."""
        with open(caminho, encoding="utf-8", newline="") as f:
            linhas = [(l.get("scientific_name", ""), l.get("family", ""), l.get("order", ""))
                      for l in csv.DictReader(f)]
        return cls(linhas)

    def taxons(self, nome: str) -> Dict[str, Optional[str]]:
        """{'especie': 'Turdus rufiventris', 'genero': 'Turdus', 'familia': 'Turdidae', 'ordem': ...}."""
        chave = _chave_especie(nome)
        genero = _genero(nome)
        if chave in self._por_especie:
            genero, familia, ordem = self._por_especie[chave]
        else:
            familia, ordem = self._por_genero.get(genero, (None, None))
        partes = chave.split()
        especie = f"{partes[0].capitalize()} {partes[1]}" if len(partes) == 2 else None
        return {"especie": especie, "genero": genero, "familia": familia, "ordem": ordem}

    def superiores(self, nome: str, rank: Optional[str] = None) -> Dict[str, Optional[str]]:
        """Gênero, família e ordem de um táxon de qualquer rank (ex.: 'Sporophila' -> Thraupidae...)."""
        rank = rank or rank_por_nome(nome)
        nome = nome_do_taxon(nome)
        if rank == "especie":
            t = self.taxons(nome)
            return {"genero": t["genero"], "familia": t["familia"], "ordem": t["ordem"]}
        if rank == "genero":
            familia, ordem = self._por_genero.get(nome, (None, None))
            return {"genero": nome, "familia": familia, "ordem": ordem}
        if rank == "familia":
            return {"genero": None, "familia": nome, "ordem": self._por_familia.get(nome)}
        return {"genero": None, "familia": None, "ordem": nome}

    def taxon(self, nome: str, rank: str) -> Optional[str]:
        return self.taxons(nome)[rank]

    def _codigo(self, rank: str, valor: Optional[str]) -> int:
        if not valor:
            return -1
        codigos = self._codigos[rank]
        if valor not in codigos:
            codigos[valor] = len(self._nomes[rank])
            self._nomes[rank].append(valor)
        return codigos[valor]

    def codigos(self, nomes: Sequence[str]) -> Dict[str, np.ndarray]:
        """{rank: array de códigos (-1 = desconhecido)} na ordem de ``nomes`` (gênero, família, ordem)."""
        linhas = []
        for nome in nomes:
            linha = self._linha_cache.get(nome)
            if linha is None:
                t = self.taxons(nome)
                linha = tuple(self._codigo(rank, t[rank]) for rank in RANKS_ACIMA)
                self._linha_cache[nome] = linha
            linhas.append(linha)
        matriz = np.array(linhas, dtype=np.int64).reshape(-1, len(RANKS_ACIMA))
        return {rank: matriz[:, i] for i, rank in enumerate(RANKS_ACIMA)}

    def nome_do_codigo(self, rank: str, codigo: int) -> str:
        return self._nomes[rank][codigo]


_taxonomia_embarcada: Optional[Taxonomia] = None
_lock = threading.Lock()


def taxonomia_embarcada() -> Taxonomia:
    """A Taxonomia do assets/ebird_taxonomy.csv (lida uma vez)."""
    global _taxonomia_embarcada
    with _lock:
        if _taxonomia_embarcada is None:
            from core.paths import APP_DIR
            caminho = APP_DIR / "assets" / "ebird_taxonomy.csv"
            _taxonomia_embarcada = Taxonomia.do_csv(caminho)
            logging.debug(f"Taxonomia embarcada: {len(_taxonomia_embarcada._por_especie)} espécies.")
        return _taxonomia_embarcada


def reescalar(probabilidades: np.ndarray, temperatura: float = 1.0) -> np.ndarray:
    """p^(1/T) renormalizado (softmax com os logits divididos por T). T = 1 devolve uma cópia normalizada."""
    p = np.asarray(probabilidades, dtype=np.float64)
    if temperatura <= 0:
        raise ValueError("A temperatura precisa ser positiva.")
    if temperatura == 1.0:
        total = p.sum()
        return p / total if total > 0 else p.copy()
    log_p = np.log(np.clip(p, 1e-300, None)) / temperatura
    log_p[p <= 0] = -np.inf
    q = np.exp(log_p - log_p.max())
    return q / q.sum()


def somar_por_rank(probabilidades: np.ndarray, codigos: np.ndarray) -> np.ndarray:
    """Soma das probabilidades por código (espécies de táxon desconhecido, -1, ficam de fora)."""
    validos = codigos >= 0
    if not validos.any():
        return np.zeros(0)
    return np.bincount(codigos[validos], weights=probabilidades[validos])


def agregar(nomes: Sequence[str], probabilidades: Sequence[float], taxonomia: Taxonomia,
            rank: str) -> List[Tuple[str, float]]:
    """[(táxon, probabilidade somada)] em ordem decrescente. ``rank='especie'`` devolve as espécies."""
    p = np.asarray(probabilidades, dtype=np.float64)
    if rank == "especie":
        ordem = np.argsort(-p)
        return [(nomes[i], float(p[i])) for i in ordem]
    codigos = taxonomia.codigos(nomes)[rank]
    somas = somar_por_rank(p, codigos)
    ordem = np.argsort(-somas)
    return [(taxonomia.nome_do_codigo(rank, int(c)), float(somas[c])) for c in ordem if somas[c] > 0]


@dataclass(frozen=True)
class Decisao:
    """Táxon proposto: rank ('especie', 'genero'...), nome e probabilidade (somada, se acima de espécie)."""
    rank: str
    nome: str
    probabilidade: float


def melhores_por_rank(nomes: Sequence[str], probabilidades: Sequence[float], taxonomia: Taxonomia,
                      temperatura: float = 1.0) -> Dict[str, Decisao]:
    """O táxon mais provável de cada rank (gênero, família e ordem pela soma das espécies)."""
    p = reescalar(np.asarray(probabilidades, dtype=np.float64), temperatura)
    if p.size == 0:
        return {}
    melhor = int(np.argmax(p))
    resultado = {"especie": Decisao("especie", nomes[melhor], float(p[melhor]))}
    codigos = taxonomia.codigos(nomes)
    for rank in RANKS_ACIMA:
        somas = somar_por_rank(p, codigos[rank])
        if somas.size:
            c = int(np.argmax(somas))
            resultado[rank] = Decisao(rank, taxonomia.nome_do_codigo(rank, c), float(somas[c]))
    return resultado


def decidir(nomes: Sequence[str], probabilidades: Sequence[float], taxonomia: Taxonomia,
            limiares: Mapping[str, Optional[float]], temperatura: float = 1.0) -> Optional[Decisao]:
    """
    Menor táxon cujo melhor candidato atinge o limiar do seu rank, na ordem espécie, gênero, família,
    ordem. Rank sem limiar (ausente ou None) é pulado. None = inconclusiva.
    """
    melhores = melhores_por_rank(nomes, probabilidades, taxonomia, temperatura)
    for rank in RANKS:
        limiar = limiares.get(rank)
        decisao = melhores.get(rank)
        if limiar is not None and decisao is not None and decisao.probabilidade >= limiar:
            return decisao
    return None

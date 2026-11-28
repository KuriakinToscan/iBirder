#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Catálogo de espécies para a busca rápida (Ctrl+K), sem internet.

Junta as tabelas já embarcadas:
  - assets/ebird_taxonomy.csv: todas as espécies do eBird (nome científico, nome em
    inglês, ordem, família);
  - assets/conservacao/aves_registradas_brasil.csv: espécies com registro de grau de
    pesquisa no Brasil (iNaturalist, place 6878), que aparecem primeiro, com o número de
    observações, o nome popular em português e os nomes alternativos (iNaturalist, pt-BR).

A busca casa nome científico, nome em inglês, nome popular e nomes alternativos. O nome
em português embarcado só serve para buscar: o nome exibido na ficha continua vindo do
WikiAves (ou do iNaturalist como reserva) depois da escolha da espécie.
"""

import csv
import logging
import threading
import unicodedata

from core.paths import APP_DIR

CSV_EBIRD = APP_DIR / "assets" / "ebird_taxonomy.csv"
CSV_BRASIL = APP_DIR / "assets" / "conservacao" / "aves_registradas_brasil.csv"

_catalogo = None
_lock = threading.Lock()


def _chave(texto):
    """Minúsculas, sem acento, hífen como espaço e sem espaços repetidos (para comparar)."""
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.lower().replace("-", " ").split())


def _especie(nome):
    return " ".join(_chave(nome).split()[:2])


def _ler_csv(caminho):
    try:
        with open(caminho, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    except OSError as e:
        logging.error(f"Catálogo de espécies: não foi possível ler {caminho}: {e}")
        return []


def _inicial(nome):
    """Primeira letra maiúscula (o iNaturalist mistura 'sabiá-poca' e 'Sabiá-poca')."""
    nome = (nome or "").strip()
    return nome[:1].upper() + nome[1:]


def _nova_especie(nome_cientifico, nome_ingles, familia, brasil):
    """Item do catálogo; brasil = dados do aves_registradas_brasil.csv ou None."""
    brasil = brasil or {}
    popular = brasil.get("nome_popular", "")
    alternativos = brasil.get("alternativos", [])
    return {
        "nome_cientifico": nome_cientifico,
        "nome_ingles": nome_ingles or "",
        "nome_popular": popular,
        "nomes_alternativos": alternativos,
        "familia": familia or "",
        "no_brasil": bool(brasil),
        "observacoes": brasil.get("observacoes", 0),
        "_cientifico": _chave(nome_cientifico),
        "_ingles": _chave(nome_ingles),
        "_popular": _chave(popular),
        "_alternativos": [_chave(n) for n in alternativos],
    }


def carregar():
    """Lista de espécies (dicts), as registradas no Brasil primeiro, depois em ordem alfabética."""
    global _catalogo
    with _lock:
        if _catalogo is not None:
            return _catalogo
        no_brasil = {}
        for l in _ler_csv(CSV_BRASIL):
            chave = _especie(l.get("nome_cientifico"))
            if not chave:
                continue
            try:
                observacoes = int(l.get("observacoes") or 0)
            except ValueError:
                observacoes = 0
            alternativos = [_inicial(n) for n in (l.get("nomes_alternativos") or "").split("|") if n.strip()]
            no_brasil[chave] = {"observacoes": observacoes, "nome_popular": _inicial(l.get("nome_popular")),
                                "alternativos": alternativos}
        vistos = set()
        catalogo = []
        for linha in _ler_csv(CSV_EBIRD):
            chave = _especie(linha.get("scientific_name"))
            if not chave or chave in vistos:
                continue
            vistos.add(chave)
            catalogo.append(_nova_especie(linha["scientific_name"], linha.get("common_name", ""),
                                          linha.get("family", ""), no_brasil.get(chave)))
        # Registradas no Brasil sem correspondência no eBird (sinônimos) também entram
        for chave in sorted(set(no_brasil) - vistos):
            catalogo.append(_nova_especie(chave.capitalize(), "", "", no_brasil[chave]))
        catalogo.sort(key=lambda e: (not e["no_brasil"], e["_cientifico"]))
        logging.debug(f"Catálogo de espécies: {len(catalogo)} ({sum(e['no_brasil'] for e in catalogo)} no Brasil).")
        _catalogo = catalogo
        return _catalogo


def _principais(especie):
    """Nomes principais: científico, inglês e nome popular preferido."""
    return [c for c in (especie["_cientifico"], especie["_ingles"], especie.get("_popular", "")) if c]


def _forca(campo, alvo, principal=True):
    """
    0 = nome principal igual, 1 = começa com o texto (ou nome alternativo igual), 2 = uma
    palavra começa com ele, 3 = só contém. Alternativo igual não vale como 0 porque há
    alternativos genéricos ("Periquito" é alternativo só do periquito-australiano).
    """
    if campo == alvo:
        return 0 if principal else 1
    if campo.startswith(alvo):
        return 1
    if f" {alvo}" in f" {campo}":
        return 2
    return 3


def buscar(texto, limite=12):
    """
    Espécies em que todas as palavras digitadas aparecem no nome científico, no nome em
    inglês, no nome popular ou num nome alternativo (sem acento, caixa ou hífen).
    Ordem: nome igual > registrada no Brasil > começa com o texto > uma palavra começa
    com ele > só contém > mais observações no Brasil > alfabética ("barro" acha o
    joão-de-barro antes do Barrow's Goldeneye). Texto com menos de 2 letras não busca nada.
    """
    alvo = _chave(texto)
    if len(alvo) < 2:
        return []
    palavras = alvo.split()
    achados = []
    for especie in carregar():
        principais = _principais(especie)
        alternativos = especie.get("_alternativos", ())
        campos = [*principais, *alternativos]
        if not all(any(p in c for c in campos) for p in palavras):
            continue
        forca = min([_forca(c, alvo) for c in principais] + [_forca(c, alvo, False) for c in alternativos])
        achados.append((forca != 0, not especie["no_brasil"], forca, -especie.get("observacoes", 0),
                        especie["_cientifico"], especie))
    achados.sort(key=lambda a: a[:5])
    return [a[5] for a in achados[:limite]]


_indices = None


def _indices_nomes():
    """
    Dicionários nome científico (gênero + espécie) -> espécie, nome em inglês -> espécie e
    nome em português (popular ou alternativo) -> [espécies], porque um nome popular pode
    valer para mais de uma espécie.
    """
    global _indices
    if _indices is None:
        por_cientifico, por_ingles, por_portugues = {}, {}, {}
        for especie in carregar():
            por_cientifico.setdefault(_especie(especie["nome_cientifico"]), especie)
            if especie["_ingles"]:
                por_ingles.setdefault(especie["_ingles"], especie)
            for nome in {especie.get("_popular", ""), *especie.get("_alternativos", ())}:
                if nome:
                    por_portugues.setdefault(nome, []).append(especie)
        _indices = (por_cientifico, por_ingles, por_portugues)
    return _indices


def resolver_nome(nome):
    """
    Nome científico da espécie (grafia do catálogo) a partir de um nome científico, com ou sem
    subespécie, ou de um nome em inglês do eBird. None se não for uma ave do catálogo
    (ex.: "Bird", "Beak", "Wildlife"), para as respostas da nuvem não virarem "espécie".
    """
    alvo = _chave(nome)
    if not alvo:
        return None
    por_cientifico, por_ingles, _ = _indices_nomes()
    especie = por_cientifico.get(" ".join(alvo.split()[:2])) or por_ingles.get(alvo)
    return especie["nome_cientifico"] if especie else None


def obter(nome):
    """Espécie do catálogo (dict com nome_cientifico, nome_ingles, familia, no_brasil) ou None."""
    alvo = _chave(nome)
    if not alvo:
        return None
    por_cientifico, _, _ = _indices_nomes()
    return por_cientifico.get(" ".join(alvo.split()[:2]))


def resolver_digitado(texto):
    """
    Texto digitado no campo e confirmado com Enter, sem sugestão escolhida.

    Devolve (nome_cientifico, ambiguas):
      - nome científico do catálogo, nome em inglês, nome popular preferido de uma só
        espécie, ou alternativo de uma só espécie sem outra parecida -> (nome científico, []);
      - nome em português de mais de uma espécie, só alternativo ("Periquito", alternativo
        do periquito-australiano mas início de dezenas de nomes) ou parcial ("sabia") ->
        (None, [espécies da busca que casam em português]), para escolher na lista;
      - nada reconhecido -> (None, []): o texto segue como nome científico, como antes.
    """
    alvo = _chave(texto)
    if not alvo:
        return None, []
    por_cientifico, por_ingles, por_portugues = _indices_nomes()
    if len(alvo.split()) >= 2 and (especie := por_cientifico.get(" ".join(alvo.split()[:2]))):
        return especie["nome_cientifico"], []
    if especie := por_ingles.get(alvo):
        return especie["nome_cientifico"], []
    portugues = {e["_cientifico"]: e for e in por_portugues.get(alvo, [])}
    preferidas = [e for e in portugues.values() if e.get("_popular") == alvo]
    if len(portugues) == 1 and preferidas:
        return preferidas[0]["nome_cientifico"], []
    # Lista para escolher: a da busca (mesma ordem das sugestões), se algum nome em
    # português casar; um nome igual que a busca deixou de fora entra no fim
    palavras = alvo.split()
    lista = [e for e in buscar(texto) if any(_todas_casam(c, palavras) for c in
                                            (e.get("_popular", ""), *e.get("_alternativos", ())))]
    if not lista and not portugues:
        return None, []
    vistos = {e["_cientifico"] for e in lista}
    lista += [e for e in portugues.values() if e["_cientifico"] not in vistos]
    if len(portugues) == 1 and len(lista) == 1:
        return lista[0]["nome_cientifico"], []  # alternativo de uma só espécie, sem outra parecida
    return None, lista[:12]


def _todas_casam(campo, palavras):
    return bool(campo) and all(p in campo for p in palavras)


def rotulo(especie, texto=None):
    """
    Texto da sugestão: 'Turdus rufiventris — Sabiá-laranjeira'. Sem nome em português,
    o inglês: 'Haemorhous cassinii — Cassin's Finch'. Com o texto digitado, mostra entre
    parênteses o nome que casou quando não foi o principal: 'Pitangus sulphuratus —
    Bem-te-vi (Great Kiskadee)' ou 'Furnarius rufus — João-de-barro (forneiro)'.
    """
    cientifico, popular, ingles = especie["nome_cientifico"], especie.get("nome_popular", ""), especie["nome_ingles"]
    if not popular:
        return f"{cientifico} — {ingles}" if ingles else cientifico
    base = f"{cientifico} — {popular}"
    palavras = _chave(texto).split() if texto else []
    if not palavras or _todas_casam(especie["_cientifico"], palavras) or \
            _todas_casam(especie.get("_popular", ""), palavras):
        return base
    for nome, chave in zip(especie.get("nomes_alternativos", ()), especie.get("_alternativos", ())):
        if _todas_casam(chave, palavras):
            return f"{base} ({nome})"
    if ingles and _todas_casam(especie["_ingles"], palavras):
        return f"{base} ({ingles})"
    return base


def buscar_taxons_superiores(texto, limite=3):
    """
    Gêneros e famílias que começam com o texto (2 letras ou mais), para a busca aceitar
    identificação acima de espécie: [{'nome_cientifico': 'Sporophila', 'rank': 'genero', ...}].
    Os registrados no Brasil primeiro.
    """
    alvo = _chave(texto)
    if len(alvo) < 2 or " " in alvo:
        return []
    achados = {}
    for especie in carregar():
        genero = especie["_cientifico"].split(" ")[0]
        familia = _chave(especie["familia"])
        for nome, rank in ((genero, "genero"), (familia, "familia")):
            if nome and nome.startswith(alvo):
                chave = (rank, nome)
                atual = achados.get(chave)
                if atual is None:
                    achados[chave] = {"nome_cientifico": nome.capitalize(), "rank": rank,
                                      "especies": 1, "no_brasil": especie["no_brasil"]}
                else:
                    atual["especies"] += 1
                    atual["no_brasil"] = atual["no_brasil"] or especie["no_brasil"]
    ordem = sorted(achados.values(), key=lambda t: (not t["no_brasil"], t["rank"] != "genero", t["nome_cientifico"]))
    return ordem[:limite]


def rotulo_taxon_superior(taxon):
    """'Sporophila sp. — gênero (40 espécies)'."""
    from modules.step1_identity.hierarquia import NOMES_RANK, rotulo_taxon
    return (f"{rotulo_taxon(taxon['nome_cientifico'], taxon['rank'])} — {NOMES_RANK[taxon['rank']]} "
            f"({taxon['especies']} espécie{'s' if taxon['especies'] != 1 else ''})")

#!/usr/bin/env python3
#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Gera o catálogo e os ícones de todas as famílias de aves (100 do Brasil + 151 do restante do mundo)
para a página de Taxonomia do iBirder Stamps.

Fonte das ilustrações: alchaincyf/huashu-bird-sticker (CC BY 4.0, ilustrações geradas por IA).
Exceção: Mohoidae (família havaiana extinta) recebe uma silhueta vetorial própria em SVG (CC0 / GPL v3).

Uso:
    .venv/bin/python tools/gerar_catalogo_familias.py
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from modules.step1_identity import hierarquia  # noqa: E402

REPO_STICKERS = "alchaincyf/huashu-bird-sticker"
URL_REPO_STICKERS = f"https://github.com/{REPO_STICKERS}"
PASTA_SAIDA = RAIZ / "assets" / "stamps_familias"
LADO_ICONE = 200
QUALIDADE_WEBP = 80

NOMES_ORDENS_PT: Dict[str, str] = {
    "Struthioniformes": "Avestruzes",
    "Casuariiformes": "Casuares e emus",
    "Apterygiformes": "Kiwis",
    "Rheiformes": "Emas",
    "Tinamiformes": "Inambus, macucos e codornas",
    "Anseriformes": "Marrecos, patos, cisnes e tachãs",
    "Galliformes": "Jacus, mutuns e galináceos",
    "Columbiformes": "Pombos e rolinhas",
    "Mesitornithiformes": "Mesitos",
    "Pterocliformes": "Cortiçóis",
    "Otidiformes": "Abetardas",
    "Musophagiformes": "Turacos",
    "Cuculiformes": "Anus, almas-de-gato e cucos",
    "Caprimulgiformes": "Bacuraus e curiangos",
    "Nyctibiiformes": "Urutaus",
    "Steatornithiformes": "Guácharo",
    "Podargiformes": "Bocas-de-sapo",
    "Aegotheliformes": "Corujinhas-noitibó",
    "Apodiformes": "Beija-flores e andorinhões",
    "Gruiformes": "Saracuras, frangos-d'água e jacamins",
    "Charadriiformes": "Maçaricos, gaivotas, trinta-réis e quero-queros",
    "Phoenicopteriformes": "Flamingos",
    "Podicipediformes": "Mergulhões",
    "Opisthocomiformes": "Cigana",
    "Eurypygiformes": "Pavãozinho-do-pará e cagu",
    "Phaethontiformes": "Rabos-de-palha",
    "Gaviiformes": "Mobelhas",
    "Sphenisciformes": "Pinguins",
    "Procellariiformes": "Albatrozes, petréis e bobos",
    "Ciconiiformes": "Cegonhas, tuiuiú e cabeça-seca",
    "Suliformes": "Fragatas, atobás, biguás e biguatinga",
    "Pelecaniformes": "Garças, socós, colhereiros e pelicanos",
    "Cathartiformes": "Urubus e condores",
    "Accipitriformes": "Gaviões, águias e águia-pescadora",
    "Strigiformes": "Corujas e suindaras",
    "Coliiformes": "Aves-rato",
    "Leptosomiformes": "Cuco-rolieiro",
    "Trogoniformes": "Surucuás e quetzais",
    "Bucerotiformes": "Calaus e poupas",
    "Coraciiformes": "Martins-pescadores, juruvas e abelharucos",
    "Piciformes": "Tucanos, pica-paus, arirambas e bicos-de-prata",
    "Cariamiformes": "Seriemas",
    "Falconiformes": "Falcões e carcarás",
    "Psittaciformes": "Papagaios, araras, periquitos e cacatuas",
    "Passeriformes": "Aves canoras e passeriformes",
}

NOMES_FAMILIAS_PT: Dict[str, str] = {
    # 100 famílias registradas no Brasil
    "Rheidae": "Emas",
    "Tinamidae": "Inambus, macucos e perdizes",
    "Anhimidae": "Tachãs e anhuma",
    "Anatidae": "Marrecos, patos e cisnes",
    "Cracidae": "Jacus, aracuãs e mutuns",
    "Numididae": "Galinhas-d'angola",
    "Odontophoridae": "Urus e codornas-do-mato",
    "Phasianidae": "Faisões, perdizes e pavões",
    "Columbidae": "Pombos e rolinhas",
    "Cuculidae": "Anus, almas-de-gato e cucos",
    "Caprimulgidae": "Bacuraus e curiangos",
    "Nyctibiidae": "Urutaus e mães-da-lua",
    "Steatornithidae": "Guácharo",
    "Apodidae": "Andorinhões e taperuçus",
    "Trochilidae": "Beija-flores",
    "Rallidae": "Saracuras, frangos-d'água e carquejas",
    "Heliornithidae": "Picaparra",
    "Aramidae": "Carão",
    "Psophiidae": "Jacamins",
    "Chionidae": "Pombas-antárticas",
    "Burhinidae": "Téus-téus-da-savana",
    "Recurvirostridae": "Pernilongos e alfaiates",
    "Haematopodidae": "Piru-pirus",
    "Charadriidae": "Quero-queros e batuíras",
    "Thinocoridae": "Agachadeiras",
    "Rostratulidae": "Narcejas-de-bico-torto",
    "Jacanidae": "Jaçanãs",
    "Scolopacidae": "Maçaricos e narcejas",
    "Glareolidae": "Perdizes-do-mar",
    "Stercorariidae": "Mandriões",
    "Laridae": "Gaivotas, trinta-réis e talha-mares",
    "Phoenicopteridae": "Flamingos",
    "Podicipedidae": "Mergulhões",
    "Opisthocomidae": "Cigana",
    "Eurypygidae": "Pavãozinho-do-pará",
    "Phaethontidae": "Rabos-de-palha",
    "Spheniscidae": "Pinguins",
    "Diomedeidae": "Albatrozes",
    "Oceanitidae": "Almas-de-mestre austrais",
    "Hydrobatidae": "Almas-de-mestre boreais",
    "Procellariidae": "Petréis, pardelas e bobos",
    "Ciconiidae": "Tuiuiú, maguari e cabeça-seca",
    "Fregatidae": "Fragatas",
    "Sulidae": "Atobás",
    "Anhingidae": "Biguatingas",
    "Phalacrocoracidae": "Biguás e corvos-marinhos",
    "Threskiornithidae": "Curicacas, guarás e colhereiros",
    "Ardeidae": "Garças e socós",
    "Pelecanidae": "Pelicanos",
    "Cathartidae": "Urubus e condores",
    "Pandionidae": "Águia-pescadora",
    "Accipitridae": "Gaviões e águias",
    "Tytonidae": "Suindaras e corujas-das-torres",
    "Strigidae": "Corujas e caburés",
    "Trogonidae": "Surucuás",
    "Momotidae": "Juruvas e udus",
    "Alcedinidae": "Martins-pescadores",
    "Bucconidae": "Rapazinhos e chora-chuvas",
    "Galbulidae": "Arirambas e bicos-de-agulha",
    "Capitonidae": "Capitães-do-mato",
    "Ramphastidae": "Tucanos e araçaris",
    "Picidae": "Pica-paus",
    "Cariamidae": "Seriemas",
    "Falconidae": "Falcões e carcarás",
    "Cacatuidae": "Cacatuas e calopsita",
    "Psittaculidae": "Periquitos do Velho Mundo",
    "Psittacidae": "Papagaios, araras e periquitos",
    "Thamnophilidae": "Chocas, formigueiros e papa-formigas",
    "Melanopareiidae": "Tapaculos-de-colar",
    "Conopophagidae": "Chupa-dentes",
    "Grallariidae": "Tororós e tovacas",
    "Rhinocryptidae": "Tapaculos e macuquinhos",
    "Formicariidae": "Tovacas e galinhas-do-mato",
    "Furnariidae": "Joões-de-barro e arapaçus",
    "Pipridae": "Tangarás e dançarinos",
    "Cotingidae": "Cotingas e anambés",
    "Tityridae": "Anambés, caneletes e bicos-chatos",
    "Oxyruncidae": "Araponga-do-horto",
    "Onychorhynchidae": "Maria-leque e assanhadinhos",
    "Tyrannidae": "Bem-te-vis e papa-moscas",
    "Vireonidae": "Juruviaras e pitiguaris",
    "Corvidae": "Gralhas e corvos",
    "Donacobiidae": "Japacanim",
    "Hirundinidae": "Andorinhas",
    "Polioptilidae": "Balança-rabos",
    "Troglodytidae": "Corruíras e cambaxirras",
    "Sturnidae": "Estorninhos",
    "Mimidae": "Sabiás-do-campo e sabiás-da-praia",
    "Turdidae": "Sabiás verdadeiros",
    "Muscicapidae": "Papa-moscas do Velho Mundo",
    "Estrildidae": "Bicos-de-lacre e diamantes",
    "Passeridae": "Pardais",
    "Motacillidae": "Caminheiros e alvéolas",
    "Fringillidae": "Pintassilgos e gaturamos",
    "Passerellidae": "Tico-ticos e tico-ticos-do-campo",
    "Icteridae": "Japus, guaxes, corrupiões e chopins",
    "Parulidae": "Pia-cobras e mariquitas",
    "Mitrospingidae": "Pipiras-de-bico-vermelho",
    "Cardinalidae": "Cardeais-do-norte e habias",
    "Thraupidae": "Saíras, sanhaços e coleiros",
    # 151 famílias fora do Brasil
    "Struthionidae": "Avestruzes",
    "Casuariidae": "Casuares e emus",
    "Apterygidae": "Kiwis",
    "Anseranatidae": "Ganso-pega",
    "Megapodiidae": "Aves-de-montículo",
    "Mesitornithidae": "Mesitos",
    "Pteroclidae": "Cortiçóis",
    "Otididae": "Abetardas",
    "Musophagidae": "Turacos",
    "Podargidae": "Bocas-de-sapo",
    "Aegothelidae": "Corujinhas-noitibó",
    "Hemiprocnidae": "Andorinhões-de-árvore",
    "Sarothruridae": "Frangos-d'água-africanos",
    "Gruidae": "Grous",
    "Pluvianellidae": "Batuíra-de-magalhães",
    "Pluvianidae": "Pássaro-crocodilo",
    "Ibidorhynchidae": "Bico-de-íbis",
    "Pedionomidae": "Andarilho-das-planícies",
    "Turnicidae": "Codornizes-de-botão",
    "Dromadidae": "Maçarico-caranguejeiro",
    "Alcidae": "Alcas, papagaios-do-mar e airos",
    "Rhynochetidae": "Cagu",
    "Gaviidae": "Mobelhas",
    "Scopidae": "Cabeça-de-martelo",
    "Balaenicipitidae": "Bico-de-sapato",
    "Sagittariidae": "Secretário",
    "Coliidae": "Aves-rato",
    "Leptosomidae": "Cuco-rolieiro",
    "Upupidae": "Poupas",
    "Phoeniculidae": "Poupas-arborícolas",
    "Bucerotidae": "Calaus",
    "Meropidae": "Abelharucos",
    "Todidae": "Todus",
    "Coraciidae": "Rolieiros",
    "Brachypteraciidae": "Rolieiros-terrestres",
    "Lybiidae": "Barbichas-africanos",
    "Megalaimidae": "Barbichas-asiáticos",
    "Semnornithidae": "Tucanos-barbudos",
    "Indicatoridae": "Indicadores-de-mel",
    "Strigopidae": "Kakapo e keas",
    "Acanthisittidae": "Carriças-da-nova-zelândia",
    "Calyptomenidae": "Bicos-largos africanos e verdes",
    "Eurylaimidae": "Bicos-largos asiáticos",
    "Sapayoidae": "Sapaioa",
    "Philepittidae": "Asitis",
    "Pittidae": "Pitas",
    "Menuridae": "Aves-lira",
    "Atrichornithidae": "Aves-dos-arbustos",
    "Ptilonorhynchidae": "Pássaros-caramancheiros",
    "Climacteridae": "Trepadeiras-australianas",
    "Maluridae": "Carriças-fada",
    "Meliphagidae": "Papa-meles",
    "Dasyornithidae": "Pássaros-cerda",
    "Pardalotidae": "Pardalotes",
    "Acanthizidae": "Carriças-australianas",
    "Pomatostomidae": "Tagarelas-australianos",
    "Orthonychidae": "Corredores-de-tronco",
    "Cinclosomatidae": "Codornas-tordo",
    "Campephagidae": "Pássaros-lagarta e minivets",
    "Mohouidae": "Cabeça-branca e afins",
    "Neosittidae": "Sitelas",
    "Psophodidae": "Pássaros-chicote",
    "Eulacestomatidae": "Bico-de-arado",
    "Oreoicidae": "Pássaros-sino",
    "Falcunculidae": "Chapim-picanço",
    "Paramythiidae": "Bicões-de-bagas",
    "Pachycephalidae": "Assobiadores",
    "Oriolidae": "Oriolos do Velho Mundo",
    "Machaerirhynchidae": "Bicos-de-barco",
    "Artamidae": "Andorinhas-da-mata e pega-australianas",
    "Rhagologidae": "Caçador-de-bagas",
    "Platysteiridae": "Olhos-de-carúncula",
    "Vangidae": "Vangas",
    "Pityriasidae": "Cabeça-de-cerda de Bornéu",
    "Aegithinidae": "Ioras",
    "Malaconotidae": "Picanços-africanos",
    "Rhipiduridae": "Rabo-de-leque",
    "Dicruridae": "Drongos",
    "Paradisaeidae": "Aves-do-paraíso",
    "Ifritidae": "Ifrita",
    "Monarchidae": "Monarcas",
    "Corcoracidae": "Graciosas e apóstolo",
    "Melampittidae": "Melampitas",
    "Platylophidae": "Gaio-picanço",
    "Laniidae": "Picanços verdadeiros",
    "Cnemophilidae": "Cetins-da-nova-guiné",
    "Melanocharitidae": "Picadores-de-bagas",
    "Callaeidae": "Cocacos e tuiu",
    "Notiomystidae": "Hihi",
    "Petroicidae": "Piscos-australianos",
    "Picathartidae": "Corvos-calvos",
    "Chaetopidae": "Saltadores-de-rocha",
    "Eupetidae": "Tagarela-rail da Malásia",
    "Hyliotidae": "Hiliotas",
    "Stenostiridae": "Papa-moscas-fada",
    "Paridae": "Chapins",
    "Remizidae": "Pássaros-penduricalho",
    "Alaudidae": "Cotovias e calhandras",
    "Panuridae": "Chapim-de-bigodes",
    "Nicatoridae": "Nicatores",
    "Macrosphenidae": "Toutinegras-africanas",
    "Cisticolidae": "Cistícolas e alfaiates",
    "Acrocephalidae": "Rouxinóis-dos-caniços",
    "Locustellidae": "Felosas-dos-juncos",
    "Bernieridae": "Toutinegras-de-madagascar",
    "Pnoepygidae": "Cupwings",
    "Pycnonotidae": "Bulbuls",
    "Phylloscopidae": "Felosas",
    "Hyliidae": "Hílias",
    "Erythrocercidae": "Papa-moscas-de-coroa",
    "Cettiidae": "Rouxinóis-bastardos",
    "Aegithalidae": "Chapins-de-rabo-longo",
    "Sylviidae": "Toutinegras",
    "Paradoxornithidae": "Bicos-de-papagaio asiáticos",
    "Zosteropidae": "Olhos-brancos",
    "Timaliidae": "Tagarelas asiáticos",
    "Pellorneidae": "Tagarelas-do-chão",
    "Leiothrichidae": "Tordos-risonhos",
    "Regulidae": "Estrelinhas",
    "Tichodromidae": "Trepadeira-dos-muros",
    "Sittidae": "Trepadeiras",
    "Salpornithidae": "Trepadeira-malhada",
    "Certhiidae": "Trepadeiras-verdadeiras",
    "Elachuridae": "Elachura",
    "Cinclidae": "Melros-d'água",
    "Buphagidae": "Pica-bois africanos",
    "Bombycillidae": "Tagarelas-da-boêmia",
    "Mohoidae": "O'os havaianos (extinta)",
    "Ptiliogonatidae": "Papa-moscas-sedosos",
    "Dulidae": "Cigarra-das-palmeiras",
    "Hylocitreidae": "Hilocítrea",
    "Hypocoliidae": "Hipocólio",
    "Promeropidae": "Papa-açúcares africanos",
    "Modulatricidae": "Garganta-pintada",
    "Dicaeidae": "Bicos-de-flor",
    "Nectariniidae": "Beija-flores do Velho Mundo",
    "Irenidae": "Aves-fada azuis",
    "Chloropseidae": "Aves-folha",
    "Peucedramidae": "Mariquita-oliva",
    "Urocynchramidae": "Rabo-rosa de Przevalski",
    "Ploceidae": "Tecelões",
    "Viduidae": "Viuvinhas africanas",
    "Prunellidae": "Ferreirinhas-alpinas",
    "Calcariidae": "Escrevedeiras-árticas",
    "Rhodinocichlidae": "Saíra-rosada",
    "Emberizidae": "Escrevedeiras",
    "Calyptophilidae": "Saíras-do-mato antilhanas",
    "Phaenicophilidae": "Saíras-das-palmeiras",
    "Zeledoniidae": "Corruíra-tordo",
    "Teretistridae": "Mariquitas-cubanas",
    "Icteriidae": "Chat-de-peito-amarelo",
}

SVG_MOHOIDAE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 160" width="200" height="160">
  <path fill="#000000" d="M16 58 C24 53, 38 49, 54 49 C58 38, 70 30, 84 31 C96 32, 105 40, 110 51 C124 62, 138 78, 152 98 C164 114, 177 126, 189 135 C180 135, 166 130, 153 121 C141 112, 129 102, 119 95 C109 101, 96 105, 84 105 L82 128 L93 136 L78 136 L73 128 L75 104 C69 102, 63 99, 58 95 L50 128 L61 136 L45 136 L41 128 L49 91 C44 82, 42 71, 45 60 C34 59, 24 60, 16 58 Z"/>
</svg>
"""


def _listar_arvore_stickers() -> Tuple[Dict[str, str], Dict[str, List[Tuple[str, str]]]]:
    proc = subprocess.run(
        [
            "gh",
            "api",
            f"repos/{REPO_STICKERS}/git/trees/main?recursive=1",
            "--jq",
            '[.tree[] | select((.path | startswith("stickers/")) and (.path | endswith(".webp"))) | .path]',
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    paths = json.loads(proc.stdout)
    by_sci: Dict[str, str] = {}
    by_fam: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
    for p in paths:
        partes = p.split("/")
        if len(partes) != 4:
            continue
        _, _ord, fam, fname = partes
        stem = fname[:-5]
        if "." in stem:
            continue
        sci = stem.replace("_", " ")
        by_sci[sci.lower()] = p
        by_fam[fam].append((sci, p))
    for fam in by_fam:
        by_fam[fam].sort(key=lambda x: x[0])
    return by_sci, by_fam


def _carregar_taxonomia_local():
    tax = hierarquia.taxonomia_embarcada()

    eb_rows = list(csv.DictReader((RAIZ / "assets" / "ebird_taxonomy.csv").open(encoding="utf-8")))
    br_rows = list(csv.DictReader((RAIZ / "assets" / "conservacao" / "aves_registradas_brasil.csv").open(encoding="utf-8")))

    ordens_seq: List[str] = []
    familias_da_ordem: Dict[str, List[str]] = defaultdict(list)
    ordem_da_familia: Dict[str, str] = {}
    especies_mundo_por_fam: Dict[str, int] = defaultdict(int)
    eb_por_fam: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
    vistas_ord = set()
    vistas_fam = set()

    for r in eb_rows:
        o = (r.get("order") or "").strip()
        fam = (r.get("family") or "").strip()
        sci = (r.get("scientific_name") or "").strip()
        cn = (r.get("common_name") or "").strip()
        if not o or not fam:
            continue
        if o not in vistas_ord:
            vistas_ord.add(o)
            ordens_seq.append(o)
        if fam not in vistas_fam:
            vistas_fam.add(fam)
            familias_da_ordem[o].append(fam)
            ordem_da_familia[fam] = o
        especies_mundo_por_fam[fam] += 1
        eb_por_fam[fam].append((sci, cn))

    br_por_fam: Dict[str, List[Tuple[int, str, str]]] = defaultdict(list)
    for r in br_rows:
        sci = (r.get("nome_cientifico") or "").strip()
        obs = int(r.get("observacoes") or 0)
        pop = (r.get("nome_popular") or "").strip()
        if pop and pop[0].islower():
            pop = pop[0].upper() + pop[1:]
        fam = tax.taxons(sci).get("familia")
        if fam:
            br_por_fam[fam].append((obs, sci, pop))

    for fam in br_por_fam:
        br_por_fam[fam].sort(key=lambda x: (-x[0], x[1]))

    return ordens_seq, familias_da_ordem, ordem_da_familia, especies_mundo_por_fam, eb_por_fam, br_por_fam


def _baixar_e_converter(selecionados: Dict[str, str], pasta_saida: Path) -> None:
    caminhos = sorted(set(selecionados.values()))
    with tempfile.TemporaryDirectory() as tmp:
        clone_dir = Path(tmp) / "stickers"
        subprocess.run(
            ["git", "clone", "--depth=1", "--filter=blob:none", "--sparse", URL_REPO_STICKERS, str(clone_dir)],
            check=True,
        )
        # Divide em lotes para não estourar limite de linha de comando
        subprocess.run(
            ["git", "-C", str(clone_dir), "sparse-checkout", "set", "--no-cone", *caminhos],
            check=True,
        )
        for fam, rel in sorted(selecionados.items()):
            origem = clone_dir / rel
            if not origem.is_file():
                raise FileNotFoundError(f"Arquivo esperado não baixado: {origem} ({fam})")
            destino = pasta_saida / f"{fam}.webp"
            with Image.open(origem) as im:
                rgba = im.convert("RGBA")
                rgba.thumbnail((LADO_ICONE, LADO_ICONE), Image.Resampling.LANCZOS)
                rgba.save(destino, format="WEBP", quality=QUALIDADE_WEBP, method=6)


def main() -> None:
    print("Lendo taxonomia eBird/Brasil...")
    ordens_seq, familias_da_ordem, ordem_da_familia, especies_mundo_por_fam, eb_por_fam, br_por_fam = (
        _carregar_taxonomia_local()
    )
    print(f"Encontradas {len(ordens_seq)} ordens, {len(ordem_da_familia)} famílias ({len(br_por_fam)} no Brasil).")

    print("Consultando árvore do repositório huashu-bird-sticker...")
    by_sci, by_fam = _listar_arvore_stickers()

    selecionados: Dict[str, str] = {}
    meta_icone: Dict[str, Tuple[str, str]] = {}
    sem_sticker: List[str] = []

    for fam in sorted(ordem_da_familia):
        br_lista = br_por_fam.get(fam, [])
        escolhido = None
        for _obs, sci, pop in br_lista:
            if sci.lower() in by_sci:
                escolhido = (sci, pop, by_sci[sci.lower()])
                break
        if escolhido is None and by_fam.get(fam):
            sci0, p0 = by_fam[fam][0]
            escolhido = (sci0, "", p0)
        if escolhido is None:
            for sci_eb, _cn in eb_por_fam.get(fam, []):
                if sci_eb.lower() in by_sci:
                    escolhido = (sci_eb, "", by_sci[sci_eb.lower()])
                    break
        if escolhido is not None:
            sci, pop, rel = escolhido
            selecionados[fam] = rel
            meta_icone[fam] = (sci, pop)
        else:
            sem_sticker.append(fam)

    print(f"Cobertura de stickers: {len(selecionados)}/{len(ordem_da_familia)}; sem sticker: {sem_sticker}")
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    for antigo in PASTA_SAIDA.glob("*"):
        if antigo.is_file():
            antigo.unlink()

    print(f"Baixando e redimensionando {len(selecionados)} ilustrações para {LADO_ICONE}px WebP sem metadados...")
    _baixar_e_converter(selecionados, PASTA_SAIDA)

    for fam in sem_sticker:
        if fam == "Mohoidae":
            (PASTA_SAIDA / "Mohoidae.svg").write_text(SVG_MOHOIDAE, encoding="utf-8")
            meta_icone[fam] = ("Moho braccatus", "O'o-de-kauai")
        else:
            raise RuntimeError(f"Família sem fallback definido: {fam}")

    ordens_json = []
    familias_json = []
    for o in ordens_seq:
        fams = familias_da_ordem[o]
        tem_br = any(f in br_por_fam for f in fams)
        ordens_json.append(
            {
                "id": o,
                "nome_pt": NOMES_ORDENS_PT.get(o, o),
                "brasil": tem_br,
                "familias": fams,
            }
        )
        for fam in fams:
            br_lista = br_por_fam.get(fam, [])
            exemplos = [pop for _obs, _sci, pop in br_lista if pop][:3]
            ext = "svg" if fam == "Mohoidae" else "webp"
            sci_ic, pop_ic = meta_icone.get(fam, ("", ""))
            nome_pt = NOMES_FAMILIAS_PT.get(fam) or (eb_por_fam[fam][0][1] if eb_por_fam.get(fam) else fam)
            familias_json.append(
                {
                    "id": fam,
                    "ordem": o,
                    "nome_pt": nome_pt,
                    "brasil": bool(br_lista),
                    "especies_br": len(br_lista),
                    "especies_mundo": especies_mundo_por_fam[fam],
                    "especie_icone": sci_ic,
                    "especie_icone_pt": pop_ic,
                    "exemplos_br": exemplos,
                    "icone": f"assets/familias/{fam}.{ext}",
                }
            )

    catalogo = {
        "versao": 1,
        "credito": {
            "texto": "Ilustrações das famílias: huashu-bird-sticker (Huashu), CC BY 4.0 (ilustrações geradas por IA).",
            "url": URL_REPO_STICKERS,
        },
        "ordens": ordens_json,
        "familias": familias_json,
    }
    (PASTA_SAIDA / "catalogo.json").write_text(
        json.dumps(catalogo, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    licenca = f"""# Licenças e créditos — ícones de famílias de aves

Os arquivos `.webp` desta pasta (`assets/stamps_familias/`) são miniaturas em 200 px sem metadados EXIF/XMP/GPS geradas a partir do repositório aberto **huashu-bird-sticker**:

- **Autor:** Huashu (alchaincyf) — <{URL_REPO_STICKERS}>
- **Licença das ilustrações:** Creative Commons Attribution 4.0 International (**CC BY 4.0**)
- **Natureza das imagens:** ilustrações geradas por IA (não são fotografias nem pranchas científicas oficiais), redimensionadas localmente por `tools/gerar_catalogo_familias.py`.
- **Exceção:** `Mohoidae.svg` (família havaiana extinta) é uma silhueta vetorial simples criada para este projeto (domínio público / CC0 1.0 / GPL v3).

A lista taxonômica (45 ordens e 251 famílias) segue `assets/ebird_taxonomy.csv` (eBird/Clements) e a marcação "Somente Brasil" (32 ordens e 100 famílias) cruza com `assets/conservacao/aves_registradas_brasil.csv`.
"""
    (PASTA_SAIDA / "LICENCA.md").write_text(licenca, encoding="utf-8")

    total_bytes = sum(p.stat().st_size for p in PASTA_SAIDA.iterdir() if p.is_file())
    print(f"Concluído! {len(familias_json)} famílias, tamanho total em assets/stamps_familias/: {total_bytes / 1024:.1f} KB")


if __name__ == "__main__":
    main()

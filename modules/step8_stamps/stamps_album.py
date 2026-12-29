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
Gerador local do álbum estático iBirder Stamps (HTML5 + CSS3 + JS + WebP).

Mantém os arquivos em ``BASE_DIR/stamps/``:
  - ``album.json``: metadados públicos das figurinhas coladas e da capa (schema v2)
  - ``fotos/t/<id>.webp``: miniaturas (lado maior <= 440 px)
  - ``fotos/h/<id>.webp``: fotos HD (lado maior <= 1920 px)
  - ``fotos/capa/<id>_t.webp`` e ``fotos/capa/<id>_h.webp``: 1 a 3 fotos de capa próprias

Política de GPS (Opção 1 — proteção inteligente):
  - Fotos públicas (espécies não ameaçadas, ou quando o usuário desmarcar a proteção):
    preservam ``latitude``/``longitude`` exatas no ``album.json`` e mantêm EXIF/GPS
    (com ``Orientation=1``) e XMP nas cópias WebP.
  - Fotos protegidas (sugerido para espécies ameaçadas MMA 148/2022, CITES Anexo I ou
    táxons superiores com espécie sensível): ocultam o município, ofuscam as coordenadas
    no ``album.json`` (~20 km, determinístico) e removem todo EXIF/GPS/XMP dos WebPs.
  - Fotos de capa personalizadas sempre saem sem EXIF/GPS.

Sem Qt: funções puras testáveis offline.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from PIL import Image, ImageOps, UnidentifiedImageError

from core.paths import APP_DIR, BASE_DIR
from modules.step1_identity import hierarquia
from modules.step3_geography import listas_conservacao
from modules.step6_persistence import registro_ibirder
from modules.step7_publicacao import inat_publicador
from modules.step8_stamps import familias_catalogo, mapa_biomas, stamps_web

LADO_THUMB = 440
QUALIDADE_THUMB = 78
LADO_HD = 1920
QUALIDADE_HD = 84

LADO_CAPA_THUMB = 960
QUALIDADE_CAPA_THUMB = 82
LADO_CAPA_HD = 1920
QUALIDADE_CAPA_HD = 86

MAX_FOTOS_CAPA = 3

VERSAO_SCHEMA = 2
ARQUIVO_ALBUM = "album.json"

CAPA_PADRAO = "mosaico"
CAPAS_ALBUM = (
    {
        "id": "mosaico",
        "alias": "m2",
        "nome": "Mosaico de figurinhas",
        "descricao": "Cabeçalho leve com barra de progresso e grade 2×2 de figurinhas em destaque.",
    },
    {
        "id": "caderno",
        "alias": "m1",
        "nome": "Caderno de campo",
        "descricao": "Visual editorial com lombada verde, título e foto emoldurada com legenda fora da imagem.",
    },
    {
        "id": "vitrine",
        "alias": "m3",
        "nome": "Vitrine fotográfica",
        "descricao": "Foto em tela cheia com logo branco monocromático e ótima leitura à distância.",
    },
    {
        "id": "colecionador",
        "alias": "m4",
        "nome": "Capa de colecionador",
        "descricao": "Cartão estilo livro de mesa com logo vertical oficial e tríptico de destaques.",
    },
    {
        "id": "galeria",
        "alias": "m5",
        "nome": "Galeria limpa",
        "descricao": "Faixa compacta no topo com filtros integrados e entrada direta na grade de figurinhas.",
    },
)

FOTOS_CAPA_PADRAO = ("papagaio.webp", "gralha.webp", "tucano.webp", "saira.webp", "sabia.webp")
FOTOS_CAPA_PADRAO_POR_ESTILO = {
    "mosaico": "tucano.webp",
    "caderno": "papagaio.webp",
    "vitrine": "gralha.webp",
    "colecionador": "papagaio.webp",
    "galeria": "sabia.webp",
}

_MAPA_ESTILOS_CAPA = {}
for _capa in CAPAS_ALBUM:
    _MAPA_ESTILOS_CAPA[_capa["id"]] = _capa["id"]
    _MAPA_ESTILOS_CAPA[_capa["alias"]] = _capa["id"]

_SVGS_MARCA = (
    "ibirder_lockup_horizontal_sem_slogan_claro.svg",
    "ibirder_lockup_horizontal_sem_slogan_escuro.svg",
    "ibirder_lockup_horizontal_1cor_branco.svg",
    "ibirder_lockup_vertical_sem_slogan_claro.svg",
    "ibirder_lockup_vertical_sem_slogan_escuro.svg",
    "ibirder_simbolo.svg",
    "ibirder_simbolo_escuro.svg",
)
_FONTE_FIGTREE = "Figtree-VariableFont_wght.ttf"
_RE_METADATA_SVG = re.compile(r"<metadata\b[^>]*>.*?</metadata>", re.IGNORECASE | re.DOTALL)

_CATEGORIAS_AMEACADAS = {"CR", "CR (PEX)", "EN", "VU"}
_CATEGORIAS_EXTENSO = (
    ("criticamente em perigo (provavelmente extinta)", "CR (PEX)"),
    ("provavelmente extinta", "CR (PEX)"),
    ("criticamente em perigo", "CR"),
    ("extinta na natureza", "EW"),
    ("regionalmente extinta", "RE"),
    ("em perigo", "EN"),
    ("vulnerável", "VU"),
    ("vulneravel", "VU"),
    ("quase ameaçada", "NT"),
    ("quase ameacada", "NT"),
    ("pouco preocupante", "LC"),
    ("dados insuficientes", "DD"),
    ("não avaliada", "NE"),
    ("nao avaliada", "NE"),
    ("extinta", "EX"),
)
_TEXTO_POR_SIGLA_MMA = {
    "CR (PEX)": "Criticamente em Perigo (CR (PEX))",
    "CR": "Criticamente em Perigo (CR)",
    "EN": "Em Perigo (EN)",
    "VU": "Vulnerável (VU)",
    "EW": "Extinta na Natureza (EW)",
    "EX": "Extinta (EX)",
    "RE": "Regionalmente Extinta (RE)",
}
_TEXTO_POR_SIGLA_IUCN = {
    "CR": "Criticamente em Perigo (CR)",
    "EN": "Em Perigo (EN)",
    "VU": "Vulnerável (VU)",
    "NT": "Quase Ameaçada (NT)",
    "LC": "Pouco Preocupante (LC)",
    "EW": "Extinta na Natureza (EW)",
    "EX": "Extinta (EX)",
    "DD": "Dados Insuficientes (DD)",
    "NE": "Não Avaliada (NE)",
}
_SIGLAS_RISCO_MMA = {"CR (PEX)", "CR", "EN", "VU", "EW", "EX", "RE"}
_SIGLAS_RISCO_IUCN = {"CR", "EN", "VU", "EW", "EX"}
_BIOMAS_TERRESTRES_IBGE = {
    "amazônia": "Amazônia",
    "amazonia": "Amazônia",
    "caatinga": "Caatinga",
    "cerrado": "Cerrado",
    "mata atlântica": "Mata Atlântica",
    "mata atlantica": "Mata Atlântica",
    "pampa": "Pampa",
    "pantanal": "Pantanal",
}
_VALORES_AUSENTES = {
    "",
    "-",
    "n/a",
    "n/d",
    "não informado",
    "nao informado",
    "não informada",
    "nao informada",
    "não mapeado",
    "nao mapeado",
    "desconhecida",
    "desconhecido",
    "não encontrado",
    "nao encontrado",
    "não disponível",
    "nao disponivel",
    "fora de área mapeada",
    "fora de area mapeada",
    "dados de bioma não carregados",
    "dados de bioma nao carregados",
    "erro no processamento",
    "não identificado",
    "nao identificado",
    "não identificada",
    "nao identificada",
}


def normalizar_estilo_capa(valor) -> str:
    """Normaliza o estilo de capa (aceita nomes e aliases m1..m5); inválido volta ao padrão."""
    chave = str(valor or "").strip().lower()
    return _MAPA_ESTILOS_CAPA.get(chave, CAPA_PADRAO)


def limpar_campo(valor) -> str:
    """Remove espaços e converte valores-sentinela ('Não informado', 'N/A', etc.) em ''."""
    texto = str(valor or "").strip()
    return "" if texto.lower() in _VALORES_AUSENTES else texto


def pasta_stamps(base_dir=None) -> Path:
    """Pasta local do álbum iBirder Stamps."""
    return Path(base_dir or BASE_DIR) / "stamps"


def _racional_para_float(valor) -> Optional[float]:
    if valor is None:
        return None
    if hasattr(valor, "numerator") and hasattr(valor, "denominator"):
        denom = float(valor.denominator)
        return float(valor.numerator) / denom if denom else None
    if isinstance(valor, tuple) and len(valor) == 2:
        denom = float(valor[1])
        return float(valor[0]) / denom if denom else None
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def _dms_para_decimal(dms, ref) -> Optional[float]:
    if dms is None:
        return None
    if isinstance(dms, (int, float)):
        dec = float(dms)
    elif hasattr(dms, "__len__") and len(dms) == 3:
        g = _racional_para_float(dms[0])
        m = _racional_para_float(dms[1])
        s = _racional_para_float(dms[2])
        if g is None or m is None or s is None:
            return None
        dec = g + m / 60.0 + s / 3600.0
    else:
        return None
    ref_s = str(ref or "").strip().upper()
    if ref_s in ("S", "W", "O"):
        dec = -abs(dec)
    return dec


def _coord_valida(lat, lon) -> Tuple[Optional[float], Optional[float]]:
    try:
        la = float(lat)
        lo = float(lon)
    except (TypeError, ValueError):
        return None, None
    if not (-90.0 <= la <= 90.0 and -180.0 <= lo <= 180.0):
        return None, None
    if abs(la) < 1e-7 and abs(lo) < 1e-7:
        return None, None
    return la, lo


def ler_gps_foto(caminho_foto) -> Tuple[Optional[float], Optional[float]]:
    """Lê (latitude, longitude) decimais do EXIF da foto original, ou (None, None)."""
    try:
        with Image.open(caminho_foto) as img:
            exif = img.getexif()
            gps_ifd = exif.get_ifd(0x8825) if exif else {}
            if not gps_ifd:
                return None, None
            lat = _dms_para_decimal(gps_ifd.get(2), gps_ifd.get(1))
            lon = _dms_para_decimal(gps_ifd.get(4), gps_ifd.get(3))
            return _coord_valida(lat, lon)
    except Exception:
        return None, None


def ofuscar_coordenadas(lat: float, lon: float, semente: str) -> Tuple[float, float]:
    """
    Desloca coordenadas de forma determinística em até ~0,10° (~11 km por eixo,
    área de ~20 km como o modo 'obscured' do iNaturalist), garantindo distância >= 0,025°.
    """
    digest = hashlib.sha256(str(semente or "").encode("utf-8")).digest()

    def _offset(b0: int, b1: int) -> float:
        u = int.from_bytes(bytes((b0, b1)), "big") / 65535.0
        mag = 0.025 + u * 0.075
        return mag if (b0 % 2 == 0) else -mag

    dlat = _offset(digest[0], digest[1])
    dlon = _offset(digest[2], digest[3])
    nova_lat = max(-89.9, min(89.9, lat + dlat))
    nova_lon = max(-179.9, min(179.9, lon + dlon))
    return round(nova_lat, 2), round(nova_lon, 2)


def dados_do_registro_exif(caminho_foto) -> dict:
    """
    Extrai os metadados já gravados no EXIF/XMP pelo iBirder (sem ExifTool e sem internet),
    permitindo publicar fotos já processadas anteriormente com todos os eixos da Página 2.
    """
    dados: dict = {}
    caminho = Path(caminho_foto)
    if not caminho.is_file():
        return dados

    registro = registro_ibirder.ler_registro(caminho)
    if registro and isinstance(registro.get("dados"), dict):
        d = registro["dados"]
        mapeamento = {
            ("Taxonomia", "ScientificName"): "nome_cientifico",
            ("Taxonomia", "CommonName"): "nome_comum",
            ("Taxonomia", "EnglishName"): "nome_ingles",
            ("Taxonomia", "Genus"): "genero",
            ("Taxonomia", "Family"): "familia",
            ("Taxonomia", "Order"): "ordem",
            ("Taxonomia", "Class"): "classe",
            ("Geografia", "Country"): "pais",
            ("Geografia", "State"): "estado",
            ("Geografia", "City"): "municipio",
            ("Geografia", "Biome"): "bioma",
            ("Geografia", "Endemism"): "endemismo",
            ("Conservacao", "IUCN"): "iucn_status",
            ("Conservacao", "Brasil"): "categoria_icmbio",
            ("Conservacao", "CITES"): "status_cites",
        }
        for chave_xmp, chave_dict in mapeamento.items():
            val = d.get(chave_xmp)
            if val:
                dados[chave_dict] = val
        rank_inat = str(d.get(("Taxonomia", "Rank")) or "").strip().lower()
        if rank_inat in hierarquia.RANK_DE_INAT:
            dados["rank"] = hierarquia.RANK_DE_INAT[rank_inat]
        end_txt = str(dados.get("endemismo") or "").lower()
        if "endêmic" in end_txt or "endemic" in end_txt:
            if "não " in end_txt or "nao " in end_txt:
                dados["ocorrencia_brasil"] = "Nativa"
            else:
                dados["ocorrencia_brasil"] = "Endêmica do Brasil"

    data = inat_publicador.ler_data_foto(caminho)
    if data:
        dados["data_foto"] = data

    lat, lon = ler_gps_foto(caminho)
    if lat is not None and lon is not None:
        dados["latitude"] = lat
        dados["longitude"] = lon
    return dados


def _converter_webp(
    img: Image.Image,
    max_lado: int,
    qualidade: int,
    exif_bytes: Optional[bytes] = None,
    xmp_bytes: Optional[bytes] = None,
) -> bytes:
    copia = img.copy()
    copia.thumbnail((max_lado, max_lado), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    opcoes = {"format": "WEBP", "quality": qualidade, "method": 4}
    if exif_bytes:
        opcoes["exif"] = exif_bytes
    if xmp_bytes:
        opcoes["xmp"] = xmp_bytes
    copia.save(buffer, **opcoes)
    return buffer.getvalue()


def _extrair_exif_xmp_preservaveis(img: Image.Image) -> Tuple[Optional[bytes], Optional[bytes]]:
    exif_bytes = None
    xmp_bytes = None
    try:
        exif = img.getexif()
        if exif and len(exif) > 0:
            # Após exif_transpose(), os pixels já estão na orientação correta:
            # forçar Orientation=1 evita que navegadores rotacionem a foto duas vezes.
            exif[0x0112] = 1
            bruto_exif = exif.tobytes()
            if bruto_exif and len(bruto_exif) <= 65536:
                exif_bytes = bruto_exif
    except Exception:
        exif_bytes = None

    xmp = img.info.get("xmp")
    if isinstance(xmp, str):
        xmp_bytes = xmp.encode("utf-8", errors="ignore")
    elif isinstance(xmp, (bytes, bytearray)):
        xmp_bytes = bytes(xmp)
    return exif_bytes, xmp_bytes


def preparar_imagens_figurinha(
    caminho_foto,
    preservar_gps: bool = True,
) -> Tuple[str, bytes, bytes]:
    """
    Lê a foto original e devolve (foto_id, webp_miniatura, webp_hd).
    - ``preservar_gps=True`` (fotos públicas): mantém EXIF/GPS (com Orientation=1) e XMP.
    - ``preservar_gps=False`` (fotos protegidas): remove totalmente EXIF, GPS e XMP.
    """
    bruto = Path(caminho_foto).read_bytes()
    foto_id = hashlib.sha256(bruto).hexdigest()[:12]
    with Image.open(io.BytesIO(bruto)) as img:
        corrigida = ImageOps.exif_transpose(img).convert("RGB")
        exif_bytes, xmp_bytes = _extrair_exif_xmp_preservaveis(img) if preservar_gps else (None, None)
        thumb = _converter_webp(
            corrigida,
            LADO_THUMB,
            QUALIDADE_THUMB,
            exif_bytes=exif_bytes if preservar_gps else None,
        )
        hd = _converter_webp(
            corrigida,
            LADO_HD,
            QUALIDADE_HD,
            exif_bytes=exif_bytes if preservar_gps else None,
            xmp_bytes=xmp_bytes if preservar_gps else None,
        )
    return foto_id, thumb, hd


def preparar_imagens_capa(caminho_foto) -> Tuple[str, bytes, bytes]:
    """
    Lê a foto de capa escolhida pelo usuário e devolve (foto_id, webp_960, webp_1920),
    corrigindo orientação EXIF e removendo totalmente metadados EXIF/GPS.
    """
    bruto = Path(caminho_foto).read_bytes()
    foto_id = hashlib.sha256(bruto).hexdigest()[:12]
    try:
        with Image.open(io.BytesIO(bruto)) as img:
            corrigida = ImageOps.exif_transpose(img).convert("RGB")
            thumb = _converter_webp(corrigida, LADO_CAPA_THUMB, QUALIDADE_CAPA_THUMB)
            hd = _converter_webp(corrigida, LADO_CAPA_HD, QUALIDADE_CAPA_HD)
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise ValueError("Não foi possível ler a imagem escolhida para a capa.") from exc
    return foto_id, thumb, hd


def _limpar_arquivos_capa_antigos(pasta: Path, manter_ids: Iterable[str] = ()) -> None:
    pasta_capa = Path(pasta) / "fotos" / "capa"
    if not pasta_capa.is_dir():
        return
    if isinstance(manter_ids, str):
        prefixos = (f"{manter_ids}_",) if manter_ids else ()
    else:
        prefixos = tuple(f"{mid}_" for mid in manter_ids if mid)
    for arq in pasta_capa.glob("*.webp"):
        if prefixos and arq.name.startswith(prefixos):
            continue
        try:
            arq.unlink()
        except OSError:
            pass


def classificar_tipo_area(bioma: str, pais: str = "") -> Tuple[str, str]:
    """
    Separa os 6 biomas terrestres oficiais do IBGE das áreas costeiras/marinhas,
    águas continentais e registros no exterior.
    """
    bio_limpo = limpar_campo(bioma)
    bio_low = bio_limpo.lower()
    if bio_low in _BIOMAS_TERRESTRES_IBGE:
        return "bioma_terrestre", _BIOMAS_TERRESTRES_IBGE[bio_low]
    if "massa dagua costeira" in bio_low or "zona econômica exclusiva" in bio_low or "zona economica exclusiva" in bio_low:
        return "zona_costeira_marinha", "Área costeira e marinha"
    if "massa dagua continental" in bio_low:
        return "agua_continental", "Águas continentais"
    if bio_limpo:
        return "bioma_terrestre", bio_limpo
    pais_low = limpar_campo(pais).lower()
    if pais_low and pais_low not in ("brasil", "brazil"):
        return "exterior", ""
    return "nao_mapeado", ""


def extrair_endemismo(dados: dict) -> Tuple[str, str]:
    """Devolve (codigo, rotulo) de endemismo sem confundir 'Não endêmico' com 'Endêmica'."""
    dados = dados or {}
    end_raw = str(dados.get("endemismo") or "").strip().lower()
    ocorrencia = str(dados.get("ocorrencia_brasil") or "").strip().lower()

    negativo = (
        end_raw in ("não", "nao", "no", "false")
        or "não endêmic" in end_raw
        or "nao endemic" in end_raw
        or "não endêmic" in ocorrencia
        or "nao endemic" in ocorrencia
    )
    if negativo:
        if "introduz" in ocorrencia or "introduz" in end_raw:
            return "introduzida", "Introduzida"
        return "nativa", "Nativa"

    if (
        end_raw in (
            "sim",
            "yes",
            "true",
            "endêmica",
            "endemica",
            "endemic",
            "endêmico do brasil",
            "endêmica do brasil",
        )
        or "endêmic" in ocorrencia
        or "endemic" in ocorrencia
    ):
        return "endemica", "Endêmica do Brasil"
    if "introduz" in ocorrencia or "introduz" in end_raw:
        return "introduzida", "Introduzida"
    if "nativ" in ocorrencia or "nativ" in end_raw:
        return "nativa", "Nativa"
    return "", ""


def _extrair_sigla_mma(dados: dict) -> str:
    categoria_raw = str(dados.get("categoria_icmbio") or "").strip()
    categoria = categoria_raw.upper()
    if categoria in _SIGLAS_RISCO_MMA:
        return categoria
    cat_low = categoria_raw.lower()
    if cat_low:
        for termo, sigla in _CATEGORIAS_EXTENSO:
            if termo in cat_low and sigla in _SIGLAS_RISCO_MMA:
                return sigla

    status_icmbio = str(dados.get("status_icmbio") or "").strip()
    status_low = status_icmbio.lower()
    if status_icmbio and not status_low.startswith(("não ameaçada", "nao ameacada")):
        status_up = status_icmbio.upper()
        for sigla in ("CR (PEX)", "CR", "EN", "VU", "EW", "EX", "RE"):
            if f"({sigla})" in status_up or status_up == sigla:
                return sigla
    return ""


def _extrair_sigla_iucn(dados: dict) -> str:
    iucn = str(dados.get("iucn_status") or "").strip().upper()
    if not iucn:
        return ""
    for sigla in ("CR", "EN", "VU", "NT", "LC", "EW", "EX", "DD", "NE"):
        if f"({sigla})" in iucn or iucn == sigla:
            return sigla
    iucn_low = iucn.lower()
    for termo, sigla in _CATEGORIAS_EXTENSO:
        if termo in iucn_low and sigla in _TEXTO_POR_SIGLA_IUCN:
            return sigla
    return ""


def _extrair_anexos_cites(cites_raw: str) -> List[str]:
    texto = str(cites_raw or "").strip().upper()
    if not texto or "NÃO LISTAD" in texto or "NAO LISTAD" in texto or "NÃO DISPON" in texto:
        return []
    achados = []
    # Aceita "Anexo I", "Anexos I e II (varia por população)", "I/NC", "I/II", "III"
    limpo = re.sub(r"\b(?:ANEXOS?|DA|CITES|VARIA|POR|POPULAÇÃO|POPULACAO|ALGUMAS|POPULAÇÕES|NÃO|LISTADAS?|E)\b", " ", texto)
    for token in re.split(r"[\s/,;()]+", limpo):
        if token in ("III", "II", "I") and token not in achados:
            achados.append(token)
    ordem = {"I": 0, "II": 1, "III": 2}
    achados.sort(key=lambda x: ordem.get(x, 9))
    return achados


def extrair_conservacao(dados: dict, completar_listas: bool = False) -> dict:
    """
    Estrutura status nacional (MMA 148/2022), global (IUCN) e CITES separando
    explicitamente risco de extinção de controle de comércio internacional.
    """
    dados = dict(dados or {})
    nome_sci = str(dados.get("nome_cientifico") or "").strip()
    rank = str(dados.get("rank") or (hierarquia.rank_por_nome(nome_sci) if nome_sci else "especie")).strip()

    mma_sigla = _extrair_sigla_mma(dados)
    cites_raw = limpar_campo(dados.get("status_cites"))
    anexos = _extrair_anexos_cites(cites_raw)

    if completar_listas and nome_sci and rank == "especie":
        if not mma_sigla and not dados.get("status_icmbio"):
            st_nac = listas_conservacao.status_nacional(nome_sci)
            if st_nac and st_nac.get("categoria"):
                mma_sigla = str(st_nac["categoria"]).strip().upper()
        if not cites_raw:
            anexo = listas_conservacao.anexo_cites(nome_sci)
            if anexo:
                cites_raw = listas_conservacao.descrever_cites(nome_sci)
                anexos = _extrair_anexos_cites(anexo)

    iucn_sigla = _extrair_sigla_iucn(dados)
    mma_texto = _TEXTO_POR_SIGLA_MMA.get(mma_sigla, "")
    iucn_texto = _TEXTO_POR_SIGLA_IUCN.get(iucn_sigla, "")
    ameacada = bool(mma_sigla in _SIGLAS_RISCO_MMA or iucn_sigla in _SIGLAS_RISCO_IUCN)

    return {
        "mma_sigla": mma_sigla,
        "mma_texto": mma_texto,
        "iucn_sigla": iucn_sigla,
        "iucn_texto": iucn_texto,
        "cites_raw": cites_raw,
        "anexos_cites": anexos,
        "ameacada": ameacada,
    }


def selos_especiais(dados: dict, conservacao: Optional[dict] = None) -> List[str]:
    """Retorna TODOS os selos aplicáveis sem short-circuit."""
    dados = dados or {}
    cons = conservacao if conservacao is not None else extrair_conservacao(dados)
    selos: List[str] = []

    end_cod, _ = extrair_endemismo(dados)
    if end_cod == "endemica":
        selos.append("Endêmica do Brasil")
    if cons.get("mma_sigla") in _SIGLAS_RISCO_MMA:
        selos.append(f"Ameaçada (MMA: {cons['mma_sigla']})")
    if cons.get("iucn_sigla") in _SIGLAS_RISCO_IUCN:
        selos.append(f"Ameaçada (IUCN: {cons['iucn_sigla']})")
    if "I" in (cons.get("anexos_cites") or []):
        selos.append("CITES Anexo I")
    return selos


def local_publico(dados: dict, ocultar_municipio: bool = False, semente: str = "") -> dict:
    """
    Extrai os metadados de localização conforme Opção 1 (proteção inteligente):
    - ``ocultar_municipio=False``: mantém município e ``latitude``/``longitude`` exatas (se houver).
    - ``ocultar_municipio=True``: oculta município e ofusca coordenadas em ``lat_aprox``/``lon_aprox``
      (~20 km), sem nunca incluir coordenadas exatas.
    """
    dados = dados or {}
    pais = limpar_campo(dados.get("pais"))
    estado = limpar_campo(dados.get("estado"))
    tipo_area, bioma_norm = classificar_tipo_area(dados.get("bioma"), pais=pais)
    municipio = "" if ocultar_municipio else limpar_campo(dados.get("municipio"))

    local = {
        "pais": pais,
        "estado": estado,
        "municipio": municipio,
        "bioma": bioma_norm,
        "municipio_ocultado": bool(ocultar_municipio),
    }
    if bioma_norm or tipo_area == "exterior":
        local["tipo_area"] = tipo_area

    lat, lon = _coord_valida(
        dados.get("latitude") if dados.get("latitude") is not None else dados.get("lat"),
        dados.get("longitude") if dados.get("longitude") is not None else dados.get("lon"),
    )
    if lat is not None and lon is not None:
        if ocultar_municipio:
            lat_ap, lon_ap = ofuscar_coordenadas(lat, lon, semente or f"{estado}|{bioma_norm}|{lat:.3f}|{lon:.3f}")
            local["lat_aprox"] = lat_ap
            local["lon_aprox"] = lon_ap
            local["gps_ocultado"] = True
            local["precisao_gps"] = "aproximada"
        else:
            local["latitude"] = round(lat, 6)
            local["longitude"] = round(lon, 6)
            local["gps_ocultado"] = False
            local["precisao_gps"] = "exata"
    return local


def especie_especial(dados: dict) -> Tuple[bool, str]:
    """Indica se a figurinha recebe selo especial (endêmica do Brasil, ameaçada ou CITES I)."""
    dados = dados or {}
    end_cod, _ = extrair_endemismo(dados)
    if end_cod == "endemica":
        return True, "Endêmica do Brasil"

    cons = extrair_conservacao(dados)
    if cons["mma_sigla"] in _CATEGORIAS_AMEACADAS:
        return True, f"Ameaçada (MMA: {cons['mma_sigla']})"

    if "I" in cons["anexos_cites"]:
        return True, "CITES Anexo I"

    if cons["iucn_sigla"] in ("CR", "EN", "VU"):
        return True, f"Ameaçada (IUCN: {cons['iucn_sigla']})"

    return False, ""


def _album_vazio() -> dict:
    return {"schema": VERSAO_SCHEMA, "figurinhas": []}


def carregar_album(pasta) -> dict:
    """Carrega o album.json local (v1 ou v2) ou devolve um álbum vazio."""
    caminho = Path(pasta) / ARQUIVO_ALBUM
    if not caminho.is_file():
        return _album_vazio()
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        if not isinstance(dados, dict) or not isinstance(dados.get("figurinhas"), list):
            return _album_vazio()
        return dados
    except (OSError, ValueError):
        return _album_vazio()


def salvar_album(pasta, album: dict) -> Path:
    """Salva album.json de forma atômica."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / ARQUIVO_ALBUM
    temporario = pasta / f"{ARQUIVO_ALBUM}.tmp"
    temporario.write_text(json.dumps(album, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporario, destino)
    return destino


def _proximo_numero(figurinhas: list) -> int:
    if not figurinhas:
        return 1
    return max(int(f.get("numero") or 0) for f in figurinhas) + 1


def definir_fotos_capa(pasta, caminhos_fotos, legenda: str = "", autor_foto: str = "") -> dict:
    """
    Salva de 1 a 3 fotografias de autoria do usuário como capa personalizada do álbum
    (WebP sem EXIF/GPS em ``fotos/capa/``) e registra metadados seguros em ``album.json``.
    """
    lista_caminhos = [c for c in (caminhos_fotos or []) if c][:MAX_FOTOS_CAPA]
    if not lista_caminhos:
        raise ValueError("Escolha pelo menos uma imagem para a capa.")

    pasta = Path(pasta)
    pasta_capa = pasta / "fotos" / "capa"
    pasta_capa.mkdir(parents=True, exist_ok=True)

    fotos_salvas = []
    ids_vistos = []
    for caminho in lista_caminhos:
        foto_id, thumb, hd = preparar_imagens_capa(caminho)
        if foto_id in ids_vistos:
            continue
        ids_vistos.append(foto_id)
        (pasta_capa / f"{foto_id}_t.webp").write_bytes(thumb)
        (pasta_capa / f"{foto_id}_h.webp").write_bytes(hd)
        fotos_salvas.append({
            "foto_id": foto_id,
            "foto_thumb": f"fotos/capa/{foto_id}_t.webp",
            "foto_hd": f"fotos/capa/{foto_id}_h.webp",
        })

    _limpar_arquivos_capa_antigos(pasta, manter_ids=ids_vistos)

    album = carregar_album(pasta)
    primeira = fotos_salvas[0]
    capa = {
        "foto_origem": "personalizada",
        "foto_id": primeira["foto_id"],
        "foto_thumb": primeira["foto_thumb"],
        "foto_hd": primeira["foto_hd"],
        "fotos": fotos_salvas,
        "legenda": str(legenda or "").strip(),
        "autor_foto": str(autor_foto or "").strip(),
    }
    album["capa"] = capa
    salvar_album(pasta, album)
    return dict(capa)


def definir_foto_capa(pasta, caminho_foto, legenda: str = "", autor_foto: str = "") -> dict:
    """Salva uma única fotografia própria como capa personalizada do álbum."""
    return definir_fotos_capa(pasta, [caminho_foto], legenda=legenda, autor_foto=autor_foto)


def definir_foto_capa_da_figurinha(pasta, figurinha_ou_id) -> dict:
    """Define uma figurinha já publicada no álbum como fotografia de destaque da capa."""
    pasta = Path(pasta)
    foto_id = str(figurinha_ou_id.get("id") if isinstance(figurinha_ou_id, dict) else figurinha_ou_id or "").strip()
    album = carregar_album(pasta)
    alvo = next((f for f in album.get("figurinhas", []) if f.get("id") == foto_id), None)
    if alvo is None:
        raise ValueError("Figurinha selecionada não encontrada neste álbum.")

    _limpar_arquivos_capa_antigos(pasta)
    album["capa"] = {
        "foto_origem": "figurinha",
        "figurinha_id": foto_id,
    }
    salvar_album(pasta, album)
    return obter_capa_album(pasta)


def limpar_foto_capa(pasta) -> dict:
    """Remove a foto de capa personalizada e volta às fotos padrão dos mockups."""
    pasta = Path(pasta)
    _limpar_arquivos_capa_antigos(pasta)
    album = carregar_album(pasta)
    capa = {"foto_origem": "automatica"}
    album["capa"] = capa
    salvar_album(pasta, album)
    return dict(capa)


def obter_capa_album(pasta) -> dict:
    """Resolve e devolve os metadados públicos seguros da foto de capa atual."""
    pasta = Path(pasta)
    album = carregar_album(pasta)
    bruta = album.get("capa") if isinstance(album.get("capa"), dict) else {}
    origem = str(bruta.get("foto_origem") or "automatica").strip().lower()

    if origem == "personalizada":
        candidatas = bruta.get("fotos") if isinstance(bruta.get("fotos"), list) else [bruta]
        validas = []
        for entry in candidatas:
            if not isinstance(entry, dict):
                continue
            rel_t = str(entry.get("foto_thumb") or "").lstrip("/")
            rel_h = str(entry.get("foto_hd") or "").lstrip("/")
            if rel_t and rel_h and (pasta / rel_t).is_file() and (pasta / rel_h).is_file():
                validas.append({
                    "foto_id": str(entry.get("foto_id") or "").strip(),
                    "foto_thumb": rel_t,
                    "foto_hd": rel_h,
                })
        if validas:
            primeira = validas[0]
            return {
                "foto_origem": "personalizada",
                "foto_id": primeira["foto_id"],
                "foto_thumb": primeira["foto_thumb"],
                "foto_hd": primeira["foto_hd"],
                "fotos": validas,
                "legenda": str(bruta.get("legenda") or "").strip(),
                "autor_foto": str(bruta.get("autor_foto") or "").strip(),
            }
        return {"foto_origem": "automatica"}

    if origem == "figurinha":
        fig_id = str(bruta.get("figurinha_id") or "").strip()
        alvo = next((f for f in album.get("figurinhas", []) if f.get("id") == fig_id), None)
        if alvo is not None:
            return {
                "foto_origem": "figurinha",
                "figurinha_id": fig_id,
                "foto_thumb": str(alvo.get("thumb") or ""),
                "foto_hd": str(alvo.get("hd") or ""),
                "numero": int(alvo.get("numero") or 0),
                "nome_comum": str(alvo.get("nome_comum") or ""),
                "nome_cientifico": str(alvo.get("nome_cientifico") or ""),
                "local": dict(alvo.get("local") or {}),
                "especial": bool(alvo.get("especial")),
                "motivo_especial": str(alvo.get("motivo_especial") or ""),
            }
        return {"foto_origem": "automatica"}

    return {"foto_origem": "automatica"}


def _mesclar_dados(dados_exif: dict, dados: Optional[dict]) -> dict:
    mesclado = dict(dados_exif or {})
    for chave, valor in (dados or {}).items():
        if valor is None:
            continue
        if isinstance(valor, str) and not limpar_campo(valor):
            if not mesclado.get(chave):
                mesclado[chave] = ""
            continue
        mesclado[chave] = valor
    return mesclado


def adicionar_figurinha(
    pasta,
    caminho_foto,
    dados: Optional[dict] = None,
    nota: str = "",
    ocultar_municipio: bool = False,
    data_foto: Optional[str] = None,
    favorita: Optional[bool] = None,
) -> dict:
    """
    Otimiza a foto em WebP (preservando EXIF/GPS nas públicas e removendo nas protegidas),
    mescla os metadados já gravados no EXIF/XMP da foto original com ``dados`` e salva
    a figurinha no formato ``schema: 2`` em ``album.json``.
    """
    pasta = Path(pasta)
    (pasta / "fotos" / "t").mkdir(parents=True, exist_ok=True)
    (pasta / "fotos" / "h").mkdir(parents=True, exist_ok=True)

    dados_exif = dados_do_registro_exif(caminho_foto)
    mesclados = _mesclar_dados(dados_exif, dados)

    foto_id, thumb, hd = preparar_imagens_figurinha(caminho_foto, preservar_gps=not ocultar_municipio)
    (pasta / "fotos" / "t" / f"{foto_id}.webp").write_bytes(thumb)
    (pasta / "fotos" / "h" / f"{foto_id}.webp").write_bytes(hd)

    album = carregar_album(pasta)
    album["schema"] = VERSAO_SCHEMA
    figurinhas = album["figurinhas"]
    existente = next((f for f in figurinhas if f.get("id") == foto_id), None)
    numero = int(existente["numero"]) if existente else _proximo_numero(figurinhas)

    nome_sci = str(mesclados.get("nome_cientifico") or "").strip()
    rank = str(mesclados.get("rank") or (hierarquia.rank_por_nome(nome_sci) if nome_sci else "especie")).strip()
    if rank not in hierarquia.RANKS:
        rank = hierarquia.rank_por_nome(nome_sci) if nome_sci else "especie"

    familia = limpar_campo(mesclados.get("familia"))
    ordem = limpar_campo(mesclados.get("ordem"))
    genero = limpar_campo(mesclados.get("genero"))
    if rank in ("familia", "ordem"):
        genero = ""
    elif not genero and nome_sci:
        genero = hierarquia.nome_do_taxon(nome_sci).split()[0]

    if nome_sci and (not familia or not ordem):
        try:
            sup = hierarquia.taxonomia_embarcada().superiores(nome_sci, rank)
            if not familia and sup.get("familia"):
                familia = str(sup["familia"])
            if not ordem and sup.get("ordem"):
                ordem = str(sup["ordem"])
            if not genero and rank in ("especie", "genero") and sup.get("genero"):
                genero = str(sup["genero"])
        except Exception:
            pass

    conservacao = extrair_conservacao(mesclados, completar_listas=True)
    end_cod, end_rot = extrair_endemismo(mesclados)
    selos = selos_especiais(mesclados, conservacao=conservacao)
    especial, motivo_especial = especie_especial(mesclados)
    if not especial and selos:
        especial = True
        motivo_especial = selos[0]

    fav_final = bool(existente.get("favorita")) if (favorita is None and existente is not None) else bool(favorita)
    data_final = str(data_foto if data_foto is not None else (dados_exif.get("data_foto") or "")).strip()

    item = {
        "id": foto_id,
        "numero": numero,
        "nome_cientifico": nome_sci,
        "nome_comum": limpar_campo(mesclados.get("nome_comum")),
        "nome_ingles": limpar_campo(mesclados.get("nome_ingles")),
        "genero": genero,
        "familia": familia,
        "ordem": ordem,
        "rank": rank,
        "endemismo": end_cod,
        "ocorrencia_brasil": end_rot,
        "conservacao": conservacao,
        "selos": selos,
        "especial": especial,
        "motivo_especial": motivo_especial,
        "favorita": fav_final,
        "local": local_publico(mesclados, ocultar_municipio=ocultar_municipio, semente=foto_id),
        "data_foto": data_final,
        "nota": str(nota or "").strip(),
        "adicionada_em": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "thumb": f"fotos/t/{foto_id}.webp",
        "hd": f"fotos/h/{foto_id}.webp",
    }

    if existente is not None:
        indice = figurinhas.index(existente)
        figurinhas[indice] = item
    else:
        figurinhas.append(item)

    figurinhas.sort(key=lambda f: int(f.get("numero") or 0))
    salvar_album(pasta, album)
    return item


def _carregar_assets_marca(assets_dir=None) -> Dict[str, bytes]:
    """Lê os logos oficiais (sem <metadata>), a fonte Figtree e as fotos padrão das capas."""
    raiz = Path(assets_dir) if assets_dir is not None else (APP_DIR / "assets")
    arquivos: Dict[str, bytes] = {}
    pasta_marca = raiz / "marca"
    for nome in _SVGS_MARCA:
        caminho = pasta_marca / nome
        if caminho.is_file():
            svg = caminho.read_text(encoding="utf-8")
            svg_limpo = _RE_METADATA_SVG.sub("", svg)
            arquivos[f"/assets/marca/{nome}"] = svg_limpo.encode("utf-8")
    caminho_fonte = raiz / _FONTE_FIGTREE
    if caminho_fonte.is_file():
        arquivos[f"/assets/{_FONTE_FIGTREE}"] = caminho_fonte.read_bytes()
    pasta_capas_padrao = raiz / "stamps_capas"
    for nome in FOTOS_CAPA_PADRAO:
        caminho_capa = pasta_capas_padrao / nome
        if caminho_capa.is_file():
            arquivos[f"/assets/capas/{nome}"] = caminho_capa.read_bytes()
    return arquivos


def gerar_arquivos_album(
    pasta,
    titulo: str = "Meu álbum de aves",
    autor: str = "",
    noindex: bool = True,
    capa_estilo: Optional[str] = None,
    capa_legenda: Optional[str] = None,
    assets_dir=None,
) -> Dict[str, bytes]:
    """
    Monta o bundle estático completo do iBirder Stamps em memória (chaves iniciando com '/'),
    pronto para publicação na Cloudflare Workers Static Assets.
    """
    pasta = Path(pasta)
    album = carregar_album(pasta)
    capa_bruta = album.get("capa") if isinstance(album.get("capa"), dict) else {}
    estilo = normalizar_estilo_capa(capa_estilo if capa_estilo is not None else capa_bruta.get("estilo"))

    capa_info = obter_capa_album(pasta)
    capa_info["estilo"] = estilo
    if capa_info.get("foto_origem") == "personalizada":
        if capa_legenda is not None:
            capa_info["legenda"] = str(capa_legenda).strip()
        if not capa_info.get("autor_foto") and autor:
            capa_info["autor_foto"] = str(autor).strip()

    payload_album = {
        "schema": VERSAO_SCHEMA,
        "titulo": titulo or "Meu álbum de aves",
        "autor": autor or "",
        "atualizado_em": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "capa": capa_info,
        "figurinhas": album.get("figurinhas", []),
    }

    css_bytes = stamps_web.CSS_ALBUM.encode("utf-8")
    js_bytes = stamps_web.JS_ALBUM.encode("utf-8")
    dados_bytes = json.dumps(payload_album, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    mapa_bytes = mapa_biomas.payload_mapa_json()
    v_css = hashlib.sha256(css_bytes).hexdigest()[:8]
    v_js = hashlib.sha256(js_bytes).hexdigest()[:8]
    v_dados = hashlib.sha256(dados_bytes).hexdigest()[:8]

    assets_marca = _carregar_assets_marca(assets_dir=assets_dir)
    usar_icone_svg = "/assets/marca/ibirder_simbolo.svg" in assets_marca

    arquivos: Dict[str, bytes] = {
        "/index.html": stamps_web.montar_html(
            titulo,
            autor,
            noindex,
            capa_estilo=estilo,
            usar_icone_svg=usar_icone_svg,
            versao_css=v_css,
            versao_js=v_js,
            versao_dados=v_dados,
        ).encode("utf-8"),
        "/styles.css": css_bytes,
        "/app.js": js_bytes,
        "/manifest.webmanifest": stamps_web.montar_manifest(titulo).encode("utf-8"),
        "/dados/album.json": dados_bytes,
        "/assets/mapa_brasil.json": mapa_bytes,
    }
    arquivos.update(assets_marca)
    arquivos.update(familias_catalogo.carregar_assets_familias(assets_dir=assets_dir))

    if capa_info.get("foto_origem") == "personalizada":
        lista_fotos = capa_info.get("fotos") or [capa_info]
        for entry in lista_fotos:
            for chave in ("foto_thumb", "foto_hd"):
                rel = str(entry.get(chave) or "").lstrip("/")
                if not rel:
                    continue
                caminho_img = pasta / rel
                if caminho_img.is_file():
                    arquivos[f"/{rel}"] = caminho_img.read_bytes()

    for fig in payload_album["figurinhas"]:
        for chave in ("thumb", "hd"):
            rel = str(fig.get(chave) or "").lstrip("/")
            if not rel:
                continue
            caminho_img = pasta / rel
            if caminho_img.is_file():
                arquivos[f"/{rel}"] = caminho_img.read_bytes()

    return arquivos

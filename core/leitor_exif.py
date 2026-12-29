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
Leitura completa de metadados EXIF e XMP de fotos sem depender de ExifTool ou Qt.

Projetado para ser rápido na varredura de milhares de arquivos (uma única abertura
via Pillow por foto) e completo na exibição de todos os campos EXIF/XMP no Índice
de Fotos Processadas.
"""

from datetime import datetime
import hashlib
import html
import logging
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from PIL import Image
from PIL.ExifTags import GPSTAGS, TAGS
from PIL.TiffImagePlugin import IFDRational

from modules.step6_persistence import registro_ibirder as reg

# Tags Windows XP armazenadas como UTF-16LE em bytes
_TAGS_XP = {"XPTitle", "XPComment", "XPAuthor", "XPKeywords", "XPSubject"}

# Prefixos legíveis de namespaces XMP mais comuns
_PREFIXOS_XMP = {
    "http://rs.tdwg.org/dwc/terms/": "dwc",
    "http://purl.org/dc/elements/1.1/": "dc",
    "http://ns.adobe.com/lightroom/1.0/": "lr",
    "http://www.metadataworkinggroup.com/schemas/regions/": "mwg-rs",
    "http://ns.adobe.com/xap/1.0/": "xmp",
    "http://ns.adobe.com/xap/1.0/mm/": "xmpMM",
    "http://ns.adobe.com/photoshop/1.0/": "photoshop",
    "http://ns.adobe.com/tiff/1.0/": "tiff",
    "http://ns.adobe.com/exif/1.0/": "exif",
    "http://ns.adobe.com/exif/1.0/aux/": "aux",
    "http://iptc.org/std/Iptc4xmpCore/1.0/xmlns/": "Iptc4xmpCore",
    "http://www.w3.org/1999/02/22-rdf-syntax-ns#": "rdf",
}

_CAMPOS_CAMERA = (
    ("Câmera", "_camera"),
    ("Lente", "LensModel"),
    ("Data da captura", "_data_captura"),
    ("ISO", "ISOSpeedRatings"),
    ("ISO (estendido)", "PhotographicSensitivity"),
    ("Abertura", "_abertura"),
    ("Exposição", "_exposicao"),
    ("Distância focal", "_focal"),
    ("Distância focal (35mm)", "_focal_35"),
    ("Compensação de exposição", "ExposureBiasValue"),
    ("Flash", "Flash"),
    ("Software", "Software"),
    ("Dimensões", "_dimensoes"),
)


def _float_seguro(valor):
    """Converte IFDRational, fração (num, den), int ou float para float; None se inválido."""
    try:
        if isinstance(valor, IFDRational):
            return float(valor)
        if isinstance(valor, tuple) and len(valor) == 2 and valor[1]:
            return float(valor[0]) / float(valor[1])
        return float(valor)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _decodificar_user_comment(bruto):
    if isinstance(bruto, (bytes, bytearray)):
        cabecalho, corpo = bytes(bruto[:8]), bytes(bruto[8:])
        if cabecalho.startswith(b"UNICODE"):
            for cod in ("utf-16-be", "utf-16-le"):
                texto = corpo.decode(cod, "ignore").strip("\x00 ")
                if texto and ("iBirder" in texto or "\x00" not in texto):
                    return texto
            return corpo.decode("utf-16-le", "ignore").strip("\x00 ")
        if cabecalho.startswith(b"ASCII"):
            return corpo.decode("utf-8", "ignore").strip("\x00 ")
        return bytes(bruto).decode("utf-8", "ignore").strip("\x00 ")
    return str(bruto or "").strip()


def _decodificar_xp(bruto):
    if isinstance(bruto, (bytes, bytearray)):
        return bytes(bruto).decode("utf-16-le", "ignore").rstrip("\x00").strip()
    if isinstance(bruto, (tuple, list)) and all(isinstance(x, int) and 0 <= x <= 255 for x in bruto):
        return bytes(bruto).decode("utf-16-le", "ignore").rstrip("\x00").strip()
    return str(bruto or "").strip()


def _formatar_valor_exif(nome, valor):
    """Formata um valor EXIF bruto para texto limpo e serializável em JSON."""
    if valor is None:
        return ""
    if nome in _TAGS_XP:
        return _decodificar_xp(valor)
    if nome == "UserComment":
        return _decodificar_user_comment(valor)
    if nome == "ExposureTime":
        f = _float_seguro(valor)
        if f and 0 < f < 1:
            return f"1/{round(1 / f)} s"
        if f is not None:
            return f"{f:g} s"
    if nome == "FNumber":
        f = _float_seguro(valor)
        if f is not None:
            return f"f/{f:g}"
    if nome in ("FocalLength", "FocalLengthIn35mmFilm"):
        f = _float_seguro(valor)
        if f is not None:
            return f"{f:g} mm"

    if isinstance(valor, IFDRational):
        f = _float_seguro(valor)
        if f is None:
            return str(valor)
        return str(int(f)) if f.is_integer() else f"{f:.4g}"
    if isinstance(valor, (bytes, bytearray)):
        if len(valor) > 128 or nome in ("MakerNote", "PrintImageMatching", "ICCProfile"):
            return f"<{len(valor)} bytes>"
        try:
            texto = bytes(valor).decode("utf-8").strip("\x00 ")
            if texto.isprintable():
                return texto
        except UnicodeDecodeError:
            pass
        return f"<{len(valor)} bytes>"
    if isinstance(valor, (tuple, list)):
        if len(valor) > 16:
            return f"<{len(valor)} itens>"
        partes = [_formatar_valor_exif("", item) for item in valor]
        return ", ".join(p for p in partes if p)
    if isinstance(valor, dict):
        return ", ".join(f"{k}: {_formatar_valor_exif(str(k), v)}" for k, v in valor.items())
    return str(valor).strip("\x00 ")


def _normalizar_data_exif(texto):
    """Converte '2026:10:16 07:35:12' para '2026-10-16 07:35:12'."""
    bruto = str(texto or "").strip()
    if not bruto:
        return ""
    for fmt_in, fmt_out in (
        ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"),
        ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"),
        ("%Y:%m:%d %H:%M", "%Y-%m-%d %H:%M"),
        ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M"),
        ("%Y:%m:%d", "%Y-%m-%d"),
    ):
        try:
            return datetime.strptime(bruto[:19], fmt_in).strftime(fmt_out)
        except ValueError:
            continue
    return bruto


def _dms_para_decimal(dms, ref):
    if not isinstance(dms, (tuple, list)) or len(dms) < 3:
        return None
    g = _float_seguro(dms[0])
    m = _float_seguro(dms[1])
    s = _float_seguro(dms[2])
    if g is None or m is None or s is None:
        return None
    dec = g + (m / 60.0) + (s / 3600.0)
    if str(ref or "").strip().upper() in ("S", "W"):
        dec = -abs(dec)
    return round(dec, 6)


def _extrair_exif_e_gps(img):
    """Lê IFD0, ExifIFD, GPSInfo e Interop via Pillow sem lançar exceção."""
    exif_bruto = {}
    gps_bruto = {}
    lat = lon = None

    try:
        exif = img.getexif()
    except Exception:
        return exif_bruto, gps_bruto, lat, lon

    if not exif:
        return exif_bruto, gps_bruto, lat, lon

    def _ler_mapa(mapa):
        for tag_id, valor in mapa.items():
            nome = TAGS.get(tag_id, f"Tag_{tag_id}")
            if nome in ("ExifOffset", "GPSInfo", "InteroperabilityOffset"):
                continue
            formatado = _formatar_valor_exif(nome, valor)
            if formatado != "":
                exif_bruto[str(nome)] = formatado

    _ler_mapa(exif)
    for ifd_id in (0x8769, 0xA005):  # ExifIFD, InteropIFD
        try:
            sub = exif.get_ifd(ifd_id)
            if sub:
                _ler_mapa(sub)
        except Exception:
            pass

    try:
        gps_ifd = exif.get_ifd(0x8825)
    except Exception:
        gps_ifd = None

    if gps_ifd:
        gps_decod = {}
        for tag_id, valor in gps_ifd.items():
            nome = GPSTAGS.get(tag_id, f"GPSTag_{tag_id}")
            gps_decod[nome] = valor
            fmt = _formatar_valor_exif(nome, valor)
            if fmt != "":
                gps_bruto[str(nome)] = fmt
        if "GPSLatitude" in gps_decod and "GPSLongitude" in gps_decod:
            lat = _dms_para_decimal(gps_decod["GPSLatitude"], gps_decod.get("GPSLatitudeRef"))
            lon = _dms_para_decimal(gps_decod["GPSLongitude"], gps_decod.get("GPSLongitudeRef"))

    return exif_bruto, gps_bruto, lat, lon


def _nome_tag_xml(tag):
    """Converte '{uri}LocalName' em 'prefixo:LocalName' legível."""
    if tag.startswith("{") and "}" in tag:
        uri, local = tag[1:].split("}", 1)
        prefixo = _PREFIXOS_XMP.get(uri)
        if not prefixo:
            partes = [p for p in re.split(r"[/#:]", uri) if p]
            prefixo = partes[-1] if partes else "xmp"
        return f"{prefixo}:{local}"
    return tag


def _extrair_xmp_completo(xmp_texto):
    """Extrai propriedades XMP (atributos e elementos) como dict {chave: valor_str}."""
    if not xmp_texto:
        return {}
    resultado = {}
    # Remove instruções <?xpacket ...?> que às vezes envolvem o XML
    limpo = re.sub(r"<\?xpacket[^>]*\?>", "", xmp_texto).strip()
    inicio = limpo.find("<")
    fim = limpo.rfind(">")
    if inicio >= 0 and fim > inicio:
        limpo = limpo[inicio:fim + 1]

    try:
        raiz = ET.fromstring(limpo)
    except ET.ParseError:
        # Fallback simples caso o XML esteja truncado ou malformado
        for m in re.finditer(r'([A-Za-z0-9_-]+:[A-Za-z0-9_-]+)="([^"]+)"', xmp_texto):
            if not m.group(1).startswith("xmlns:"):
                resultado[m.group(1)] = html.unescape(m.group(2).strip())
        return resultado

    ignorar = {"x:xmpmeta", "rdf:RDF", "rdf:Description", "rdf:Bag", "rdf:Seq", "rdf:Alt", "rdf:li"}

    for elem in raiz.iter():
        nome_elem = _nome_tag_xml(elem.tag)
        for attr_k, attr_v in elem.attrib.items():
            nome_attr = _nome_tag_xml(attr_k)
            if nome_attr in ("rdf:about", "rdf:parseType") or nome_attr.startswith("xmlns"):
                continue
            val = attr_v.strip()
            if val:
                resultado[nome_attr] = val

        if nome_elem in ignorar:
            continue
        # Lista RDF (<rdf:Bag>/<rdf:Seq>/<rdf:Alt> com <rdf:li>)
        itens_li = [li.text.strip() for li in elem.iter() if _nome_tag_xml(li.tag) == "rdf:li" and li.text and li.text.strip()]
        if itens_li:
            unicos = list(dict.fromkeys(itens_li))
            resultado[nome_elem] = "; ".join(unicos)
        elif elem.text and elem.text.strip():
            resultado[nome_elem] = elem.text.strip()

    return dict(sorted(resultado.items()))


def _montar_camera(exif_bruto):
    make = str(exif_bruto.get("Make") or "").strip()
    model = str(exif_bruto.get("Model") or "").strip()
    if make and model:
        return model if model.lower().startswith(make.lower()) else f"{make} {model}"
    return model or make


def _formatar_tamanho(n_bytes):
    if n_bytes < 1024:
        return f"{n_bytes} B"
    if n_bytes < 1024 * 1024:
        return f"{n_bytes / 1024:.1f} KB"
    return f"{n_bytes / (1024 * 1024):.2f} MB"


def calcular_hash_arquivo(caminho, tamanho_bloco=65536):
    """SHA-256 hexadecimal do arquivo (rápido em blocos de 64 KB) para identificar fotos movidas."""
    h = hashlib.sha256()
    try:
        with open(caminho, "rb") as f:
            while bloco := f.read(tamanho_bloco):
                h.update(bloco)
        return h.hexdigest()
    except OSError as e:
        logging.debug(f"Não foi possível calcular hash de {caminho}: {e}")
        return ""


def ler_metadados_completos(caminho, apenas_processadas=False):
    """
    Lê metadados completos (registro iBirder, publicações, EXIF, GPS, XMP e arquivo)
    de uma imagem em uma única passagem via Pillow.

    Quando `apenas_processadas=True`, retorna `None` imediatamente se a foto não tiver
    registro do iBirder (otimização para varredura de grandes coleções).
    Retorna `None` se o arquivo não puder ser aberto como imagem.
    """
    caminho_path = Path(caminho)
    try:
        stat = caminho_path.stat()
    except OSError as e:
        logging.debug(f"Não foi possível acessar {caminho_path}: {e}")
        return None

    try:
        with Image.open(caminho_path) as img:
            xmp_texto = reg._xmp_bruto(img)
            comentario = reg._comentario_exif(img)
            registro = reg._montar_registro(xmp_texto, comentario, caminho=caminho_path)
            if apenas_processadas and registro is None:
                return None

            largura, altura = img.size
            formato = img.format or caminho_path.suffix.lstrip(".").upper()
            exif_bruto, gps_bruto, lat, lon = _extrair_exif_e_gps(img)
    except Exception as e:
        logging.debug(f"Não foi possível abrir a imagem {caminho_path}: {e}")
        return None

    xmp_dict = _extrair_xmp_completo(xmp_texto)
    dados_ib = (registro or {}).get("dados") or {}

    stamps = reg.extrair_publicacao_stamps(registro=registro, xmp_bruto=xmp_texto, exif_dict=exif_bruto)
    inat = reg.extrair_publicacao_inaturalist(registro)

    camera = _montar_camera(exif_bruto)
    lente = str(exif_bruto.get("LensModel") or xmp_dict.get("aux:Lens") or "").strip()
    data_captura = _normalizar_data_exif(
        exif_bruto.get("DateTimeOriginal")
        or exif_bruto.get("DateTimeDigitized")
        or exif_bruto.get("DateTime")
    )

    processado_em = ""
    if registro and registro.get("data"):
        processado_em = registro["data"].strftime("%Y-%m-%d %H:%M")
    elif ("Registro", "Data") in dados_ib:
        processado_em = dados_ib[("Registro", "Data")]

    nome_original = (registro or {}).get("nome_original") or reg.nome_preservado(xmp_texto) or ""

    # Monta grupos legíveis para exibição no painel de detalhes (salvos em exif_json)
    grupo_ibirder = {}
    for (secao, chave), valor in dados_ib.items():
        if secao == "Publicacao":
            continue
        rotulo = reg.ROTULOS.get((secao, chave), f"{secao} · {chave}")
        grupo_ibirder[rotulo] = valor
    if registro and registro.get("comentario"):
        grupo_ibirder["Comentário iBirder"] = registro["comentario"]

    grupo_publicacoes = {}
    grupo_publicacoes["iBirder Stamps"] = (
        f"Publicado ({stamps['id']})" if stamps["publicado"] and stamps["id"]
        else ("Publicado" if stamps["publicado"] else "Não publicado")
    )
    if stamps["detalhe"]:
        grupo_publicacoes["Tag iBirder Stamps"] = stamps["detalhe"]
    grupo_publicacoes["iNaturalist"] = (
        f"Publicado (observação {inat['id']})" if inat["publicado"] else "Não publicado"
    )
    for (secao, chave), valor in dados_ib.items():
        if secao == "Publicacao" and chave.lower() not in ("inaturalist", "ibirderstamps", "stamps"):
            grupo_publicacoes[chave] = valor

    aux_camera = {
        "_camera": camera,
        "_data_captura": data_captura,
        "_abertura": exif_bruto.get("FNumber", ""),
        "_exposicao": exif_bruto.get("ExposureTime", ""),
        "_focal": exif_bruto.get("FocalLength", ""),
        "_focal_35": exif_bruto.get("FocalLengthIn35mmFilm", ""),
        "_dimensoes": f"{largura} × {altura} px" if largura and altura else "",
    }
    grupo_camera = {}
    for rotulo, chave in _CAMPOS_CAMERA:
        valor = aux_camera[chave] if chave.startswith("_") else exif_bruto.get(chave, "")
        if valor:
            grupo_camera[rotulo] = str(valor)

    grupo_gps = {}
    if lat is not None and lon is not None:
        grupo_gps["Latitude"] = f"{lat:.6f}"
        grupo_gps["Longitude"] = f"{lon:.6f}"
    for k, v in sorted(gps_bruto.items()):
        grupo_gps[k] = v

    foto_uid = (
        (registro or {}).get("foto_uid")
        or str(exif_bruto.get("ImageUniqueID") or "").strip()
        or str(xmp_dict.get("xmpMM:DocumentID") or "").strip()
    )
    hash_arquivo = calcular_hash_arquivo(caminho_path)

    grupo_arquivo = {
        "Nome atual": caminho_path.name,
        "Pasta": str(caminho_path.parent),
        "Tamanho": _formatar_tamanho(stat.st_size),
        "Formato": str(formato),
        "Dimensões": f"{largura} × {altura} px",
        "Modificado em": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
    }
    if nome_original:
        grupo_arquivo["Nome original"] = nome_original
    if foto_uid:
        grupo_arquivo["Identificador único"] = foto_uid
    if hash_arquivo:
        grupo_arquivo["SHA-256"] = hash_arquivo

    exif_grupos = {}
    for titulo, conteudo in (
        ("Espécie e iBirder", grupo_ibirder),
        ("Publicações", grupo_publicacoes),
        ("Câmera e captura", grupo_camera),
        ("GPS", grupo_gps),
        ("XMP e Darwin Core", xmp_dict),
        ("EXIF completo", dict(sorted(exif_bruto.items()))),
        ("Arquivo", grupo_arquivo),
    ):
        if conteudo:
            exif_grupos[titulo] = conteudo

    try:
        caminho_norm = str(caminho_path.resolve())
    except OSError:
        caminho_norm = str(caminho_path.absolute())

    return {
        "processada": registro is not None,
        "foto_uid": foto_uid,
        "hash_arquivo": hash_arquivo,
        "caminho": caminho_norm,
        "pasta": str(Path(caminho_norm).parent),
        "nome_arquivo": Path(caminho_norm).name,
        "nome_original": nome_original,
        "tamanho_bytes": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
        "nome_cientifico": dados_ib.get(("Taxonomia", "ScientificName"), ""),
        "nome_comum": dados_ib.get(("Taxonomia", "CommonName"), ""),
        "nome_ingles": dados_ib.get(("Taxonomia", "EnglishName"), ""),
        "rank": dados_ib.get(("Taxonomia", "Rank"), ""),
        "familia": dados_ib.get(("Taxonomia", "Family"), ""),
        "ordem": dados_ib.get(("Taxonomia", "Order"), ""),
        "genero": dados_ib.get(("Taxonomia", "Genus"), ""),
        "pais": dados_ib.get(("Geografia", "Country"), ""),
        "estado": dados_ib.get(("Geografia", "State"), ""),
        "municipio": dados_ib.get(("Geografia", "City"), ""),
        "bioma": dados_ib.get(("Geografia", "Biome"), ""),
        "endemismo": dados_ib.get(("Geografia", "Endemism"), ""),
        "iucn": dados_ib.get(("Conservacao", "IUCN"), ""),
        "status_brasil": dados_ib.get(("Conservacao", "Brasil"), ""),
        "cites": dados_ib.get(("Conservacao", "CITES"), ""),
        "latitude": lat,
        "longitude": lon,
        "data_captura": data_captura,
        "processado_em": processado_em,
        "versao_ibirder": (registro or {}).get("versao") or "",
        "publicado_stamps": bool(stamps["publicado"]),
        "stamps_id": stamps["id"],
        "stamps_detalhe": stamps["detalhe"],
        "publicado_inat": bool(inat["publicado"]),
        "inat_id": inat["id"],
        "camera": camera,
        "lente": lente,
        "exif_grupos": exif_grupos,
    }

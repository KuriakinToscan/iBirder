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
Leitura do registro que o próprio iBirder grava nas fotos.

Detecta fotos já processadas a partir de:
- palavras-chave hierárquicas "iBirder|Seção|Chave|Valor" (XMP lr/mwg-rs:hierarchicalSubject);
- comentário EXIF "Registrado via iBirder" (UserComment).

A partir da v1.3 também é gravado "iBirder|Registro|Data|AAAA-MM-DD HH:MM",
"iBirder|Registro|Versao|x.y" e "iBirder|Arquivo|NomeOriginal|<nome>". Fotos gravadas por versões anteriores não têm data.

Só usa o Pillow (sem ExifTool): rápido o bastante para rodar a cada foto aberta.
"""

import html
import logging
import re
from datetime import datetime
from pathlib import Path

from PIL import Image

PREFIXO = "iBirder|"

# Rótulos legíveis para as chaves gravadas (exif_manager)
ROTULOS = {
    ("Taxonomia", "ScientificName"): "Nome científico",
    ("Taxonomia", "CommonName"): "Nome comum",
    ("Taxonomia", "EnglishName"): "Nome em inglês",
    ("Taxonomia", "Genus"): "Gênero",
    ("Taxonomia", "Family"): "Família",
    ("Taxonomia", "Order"): "Ordem",
    ("Taxonomia", "Class"): "Classe",
    ("Geografia", "Country"): "País",
    ("Geografia", "State"): "Estado",
    ("Geografia", "City"): "Município",
    ("Geografia", "Biome"): "Bioma",
    ("Geografia", "Endemism"): "Endemismo",
    ("Conservacao", "IUCN"): "IUCN",
    ("Conservacao", "Brasil"): "Lista nacional (MMA)",
    ("Conservacao", "CITES"): "CITES",
    ("Publicacao", "iNaturalist"): "Observação no iNaturalist",
    ("Publicacao", "iBirderStamps"): "Álbum iBirder Stamps",
    ("Publicacao", "iBirderStamps"): "Publicado no iBirder Stamps",
    ("Publicacao", "Stamps"): "Publicado no iBirder Stamps",
    ("Arquivo", "Id"): "Identificador único",
}
SECOES = {"Taxonomia": "Espécie", "Geografia": "Local", "Conservacao": "Conservação", "Publicacao": "Publicação"}

_SERVICOS_STAMPS = {"ibirderstamps", "stamps", "ibirder_stamps", "ibirder-stamps"}
_VALORES_FALSOS = {"0", "false", "nao", "não", "no", "pendente", "nenhum", "none"}


def _xmp_bruto(img):
    """Pacote XMP como texto (JPEG/WebP: info['xmp']; PNG: chave XML:com.adobe.xmp; TIFF: tag 700)."""
    dado = img.info.get("xmp") or img.info.get("XML:com.adobe.xmp")
    if dado is None and hasattr(img, "tag_v2"):
        dado = img.tag_v2.get(700)
    if isinstance(dado, (bytes, bytearray)):
        dado = dado.decode("utf-8", "ignore")
    return dado or ""


def _comentario_exif(img):
    try:
        bruto = img.getexif().get_ifd(0x8769).get(0x9286)  # ExifIFD -> UserComment
    except Exception:
        return ""
    if isinstance(bruto, (bytes, bytearray)):
        cabecalho, corpo = bytes(bruto[:8]), bytes(bruto[8:])
        if cabecalho.startswith(b"UNICODE"):
            for codificacao in ("utf-16-be", "utf-16-le"):
                texto = corpo.decode(codificacao, "ignore")
                if "iBirder" in texto:
                    return texto.strip("\x00 ")
            return corpo.decode("utf-16-le", "ignore").strip("\x00 ")
        return corpo.decode("utf-8", "ignore").strip("\x00 ")
    return str(bruto or "")


def tags_ibirder(xmp):
    """Lista de tags 'iBirder|...' do XMP, sem repetição (lr e mwg-rs gravam as mesmas)."""
    vistas = []
    for item in re.findall(r"<rdf:li[^>]*>(.*?)</rdf:li>", xmp, flags=re.S):
        valor = html.unescape(item.strip())
        if valor.startswith(PREFIXO) and valor not in vistas:
            vistas.append(valor)
    return vistas


def nome_preservado(xmp):
    """Nome original do arquivo (XMP xmpMM:PreservedFileName, gravado pelo iBirder e pelo Lightroom)."""
    m = (re.search(r'xmpMM:PreservedFileName="([^"]*)"', xmp)
         or re.search(r"<xmpMM:PreservedFileName>(.*?)</xmpMM:PreservedFileName>", xmp, flags=re.S))
    return html.unescape(m.group(1).strip()) if m else None


def ler_nome_preservado(caminho):
    try:
        with Image.open(caminho) as img:
            return nome_preservado(_xmp_bruto(img))
    except Exception:
        return None


def registro_de_imagem(img, caminho=None):
    """
    Lê o registro do iBirder a partir de um objeto PIL.Image já aberto.
    Retorna None se a foto nunca foi processada pelo iBirder.
    """
    xmp = _xmp_bruto(img)
    comentario = _comentario_exif(img)
    return _montar_registro(xmp, comentario, caminho=caminho)


def _montar_registro(xmp, comentario, caminho=None):
    tags = tags_ibirder(xmp)
    if not tags and "via iBirder" not in comentario:
        return None

    dados = {}
    for tag in tags:
        partes = tag.split("|", 3)
        if len(partes) == 4:
            dados[(partes[1], partes[2])] = partes[3]

    data = None
    if ("Registro", "Data") in dados:
        try:
            data = datetime.strptime(dados[("Registro", "Data")], "%Y-%m-%d %H:%M")
        except ValueError:
            pass
    modificado = None
    if caminho is not None:
        try:
            modificado = datetime.fromtimestamp(Path(caminho).stat().st_mtime)
        except OSError:
            modificado = None

    return {
        "tags": tags,
        "dados": dados,
        "data": data,
        "versao": dados.get(("Registro", "Versao")),
        "comentario": comentario,
        "modificado_em": modificado,
        "nome_original": nome_preservado(xmp) or dados.get(("Arquivo", "NomeOriginal")),
        "foto_uid": dados.get(("Arquivo", "Id")) or "",
    }


def ler_registro(caminho):
    """
    Retorna None se a foto nunca foi processada pelo iBirder; senão um dict com:
      tags (lista bruta), dados {(seção, chave): valor}, data (datetime|None),
      versao (str|None), comentario (str), modificado_em (datetime do arquivo),
      nome_original (str|None: nome do arquivo antes de ser renomeado).
    """
    try:
        with Image.open(caminho) as img:
            xmp = _xmp_bruto(img)
            comentario = _comentario_exif(img)
    except Exception as e:
        logging.debug(f"Não foi possível ler metadados de {caminho}: {e}")
        return None

    return _montar_registro(xmp, comentario, caminho=caminho)


def extrair_publicacao_inaturalist(registro):
    """Extrai status de publicação no iNaturalist a partir do registro do iBirder."""
    if not registro:
        return {"publicado": False, "id": ""}
    valor = str((registro.get("dados") or {}).get(("Publicacao", "iNaturalist"), "")).strip()
    if valor and valor.lower() not in _VALORES_FALSOS:
        return {"publicado": True, "id": valor}
    return {"publicado": False, "id": ""}


def extrair_publicacao_stamps(registro=None, xmp_bruto="", exif_dict=None):
    """
    Detecta se a foto já foi publicada no iBirder Stamps por meio de tags EXIF/XMP.

    Reconhece:
    - Padrão iBirder: iBirder|Publicacao|iBirderStamps|<id> (ou sem <id>)
    - Variações hierárquicas: iBirder|Publicacao|Stamps|<id>, iBirder|Stamps|<chave>|<valor>
    - Atributos/elementos XMP com 'iBirderStamps' ou 'Stamps' (ex.: ibirder:StampsId="...")
    - Palavras-chave/comentários EXIF contendo 'iBirderStamps'
    """
    if registro:
        dados = registro.get("dados") or {}
        for (secao, chave), valor in dados.items():
            s_low, c_low = secao.lower(), chave.lower()
            if (s_low == "publicacao" and c_low in _SERVICOS_STAMPS) or s_low in _SERVICOS_STAMPS:
                val = str(valor or "").strip()
                if val.lower() in _VALORES_FALSOS:
                    return {"publicado": False, "id": "", "detalhe": ""}
                detalhe = f"iBirder|{secao}|{chave}|{val}" if val else f"iBirder|{secao}|{chave}"
                id_stamps = "" if val.lower() in ("sim", "true", "1", "yes", "publicado") else val
                return {"publicado": True, "id": id_stamps, "detalhe": detalhe}

        for tag in registro.get("tags") or ():
            partes = [p.strip() for p in tag.split("|")]
            if len(partes) >= 3 and partes[0].lower() == "ibirder":
                if (partes[1].lower() == "publicacao" and partes[2].lower() in _SERVICOS_STAMPS) or partes[1].lower() in _SERVICOS_STAMPS:
                    val = partes[3] if len(partes) >= 4 else ""
                    if val.lower() in _VALORES_FALSOS:
                        return {"publicado": False, "id": "", "detalhe": ""}
                    id_stamps = "" if val.lower() in ("sim", "true", "1", "yes", "publicado") else val
                    return {"publicado": True, "id": id_stamps, "detalhe": tag}

    if xmp_bruto:
        # Atributos XMP: ex. ibirder:iBirderStamps="123" ou ibirder:StampsId="abc"
        for m in re.finditer(r'([A-Za-z0-9_-]+:[A-Za-z0-9_-]*(?:ibirderstamps|stamps)[A-Za-z0-9_-]*)="([^"]*)"', xmp_bruto, flags=re.I):
            chave, val = m.group(1), html.unescape(m.group(2).strip())
            if val and val.lower() not in _VALORES_FALSOS:
                id_stamps = "" if val.lower() in ("sim", "true", "1", "yes", "publicado") else val
                return {"publicado": True, "id": id_stamps, "detalhe": f"{chave}={val}"}
        # Elementos XMP: ex. <ibirder:StampsId>123</ibirder:StampsId>
        for m in re.finditer(r"<([A-Za-z0-9_-]+:[A-Za-z0-9_-]*(?:ibirderstamps|stamps)[A-Za-z0-9_-]*)[^>]*>(.*?)</\1>", xmp_bruto, flags=re.I | re.S):
            chave = m.group(1)
            val = html.unescape(re.sub(r"<[^>]+>", "", m.group(2)).strip())
            if val and val.lower() not in _VALORES_FALSOS:
                id_stamps = "" if val.lower() in ("sim", "true", "1", "yes", "publicado") else val
                return {"publicado": True, "id": id_stamps, "detalhe": f"{chave}={val}"}
        # Palavras-chave XMP soltas (dc:subject / lr:hierarchicalSubject): "iBirderStamps" ou "iBirderStamps:123"
        for item in re.findall(r"<rdf:li[^>]*>(.*?)</rdf:li>", xmp_bruto, flags=re.S):
            val = html.unescape(item.strip())
            low = val.lower()
            if low == "ibirderstamps" or low.startswith(("ibirderstamps:", "ibirderstamps|", "ibirderstamps/")):
                resto = val[len("iBirderStamps"):].lstrip(":|/ ").strip()
                if resto.lower() in _VALORES_FALSOS:
                    return {"publicado": False, "id": "", "detalhe": ""}
                return {"publicado": True, "id": resto, "detalhe": val}

    if exif_dict:
        for campo in ("XPKeywords", "UserComment", "XPComment", "ImageDescription"):
            texto = str(exif_dict.get(campo) or "")
            if "ibirderstamps" in texto.lower():
                m = re.search(r"iBirderStamps(?:[:|=]\s*([^\s;,]+))?", texto, flags=re.I)
                id_stamps = (m.group(1).strip() if m and m.group(1) else "")
                if id_stamps.lower() in _VALORES_FALSOS:
                    return {"publicado": False, "id": "", "detalhe": ""}
                return {"publicado": True, "id": id_stamps, "detalhe": f"{campo}: {m.group(0) if m else texto}"}

    return {"publicado": False, "id": "", "detalhe": ""}


def resumo_legivel(registro):
    """[(seção legível, [(rótulo, valor), ...]), ...] na ordem Espécie, Local, Conservação."""
    grupos = []
    for secao, titulo in SECOES.items():
        itens = [(ROTULOS.get((secao, chave), chave), valor)
                 for (s, chave), valor in registro["dados"].items() if s == secao]
        if itens:
            grupos.append((titulo, itens))
    return grupos


def descrever_quando(registro):
    if registro.get("data"):
        texto = registro["data"].strftime("%d/%m/%Y às %H:%M")
        return texto + (f" (iBirder v{registro['versao']})" if registro.get("versao") else "")
    if registro.get("modificado_em"):
        return ("data não registrada (gravado por versão anterior à 1.3); arquivo modificado em "
                + registro["modificado_em"].strftime("%d/%m/%Y às %H:%M"))
    return "data não registrada (gravado por versão anterior à 1.3)"

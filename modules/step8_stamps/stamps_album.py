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
Gerador local do álbum estático iBirder Stamps (HTML5 + CSS3 + JS + WebP sem GPS).

Mantém os arquivos em ``BASE_DIR/stamps/``:
  - ``album.json``: metadados públicos das figurinhas coladas e da capa
  - ``fotos/t/<id>.webp``: miniaturas (lado maior <= 440 px)
  - ``fotos/h/<id>.webp``: fotos HD (lado maior <= 1920 px)
  - ``fotos/capa/<id>_t.webp`` e ``fotos/capa/<id>_h.webp``: 1 a 3 fotos de capa próprias

As imagens exportadas nunca recebem dados EXIF nem coordenadas de GPS. O site gerado
reproduz fielmente os 5 mockups aprovados (com as fotografias de aves padrão em
``assets/stamps_capas/``), permite trocar estilo e fotos de capa quando o usuário quiser
e funciona em smartphones, tablets, PCs e Smart TVs.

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
from typing import Dict, Iterable, Optional, Tuple

from PIL import Image, ImageOps, UnidentifiedImageError

from core.paths import APP_DIR, BASE_DIR
from modules.step8_stamps import stamps_web

LADO_THUMB = 440
QUALIDADE_THUMB = 78
LADO_HD = 1920
QUALIDADE_HD = 84

LADO_CAPA_THUMB = 960
QUALIDADE_CAPA_THUMB = 82
LADO_CAPA_HD = 1920
QUALIDADE_CAPA_HD = 86

MAX_FOTOS_CAPA = 3

VERSAO_SCHEMA = 1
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
    ("criticamente em perigo", "CR"),
    ("em perigo", "EN"),
    ("vulnerável", "VU"),
    ("vulneravel", "VU"),
)
_RE_CITES_ANEXO_I = re.compile(r"\bAnexos?\s+I(?:\b|\s+e\b)")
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


def _converter_webp(img: Image.Image, max_lado: int, qualidade: int) -> bytes:
    copia = img.copy()
    copia.thumbnail((max_lado, max_lado), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    # Não passar exif= remove GPS e demais metadados sensíveis da cópia web
    copia.save(buffer, format="WEBP", quality=qualidade, method=4)
    return buffer.getvalue()


def preparar_imagens_figurinha(caminho_foto) -> Tuple[str, bytes, bytes]:
    """
    Lê a foto original e devolve (foto_id, webp_miniatura, webp_hd), sem EXIF nem GPS.
    O ``foto_id`` deriva do SHA-256 do conteúdo original para evitar duplicação e reenvios.
    """
    bruto = Path(caminho_foto).read_bytes()
    foto_id = hashlib.sha256(bruto).hexdigest()[:12]
    with Image.open(io.BytesIO(bruto)) as img:
        corrigida = ImageOps.exif_transpose(img).convert("RGB")
        thumb = _converter_webp(corrigida, LADO_THUMB, QUALIDADE_THUMB)
        hd = _converter_webp(corrigida, LADO_HD, QUALIDADE_HD)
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


def local_publico(dados: dict, ocultar_municipio: bool = False) -> dict:
    """Extrai apenas dados públicos de localização (nunca inclui latitude/longitude)."""
    dados = dados or {}
    municipio = "" if ocultar_municipio else limpar_campo(dados.get("municipio"))
    return {
        "pais": limpar_campo(dados.get("pais")),
        "estado": limpar_campo(dados.get("estado")),
        "municipio": municipio,
        "bioma": limpar_campo(dados.get("bioma")),
        "municipio_ocultado": bool(ocultar_municipio),
    }


def especie_especial(dados: dict) -> Tuple[bool, str]:
    """Indica se a figurinha recebe selo especial (endêmica do Brasil ou ameaçada)."""
    dados = dados or {}
    endemismo = str(dados.get("endemismo") or "").strip().lower()
    ocorrencia = str(dados.get("ocorrencia_brasil") or "").strip().lower()
    if (
        endemismo in (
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
        return True, "Endêmica do Brasil"

    categoria_raw = str(dados.get("categoria_icmbio") or "").strip()
    categoria = categoria_raw.upper()
    if categoria in _CATEGORIAS_AMEACADAS:
        return True, f"Ameaçada (MMA: {categoria})"
    categoria_lower = categoria_raw.lower()
    for termo, sigla in _CATEGORIAS_EXTENSO:
        if termo in categoria_lower:
            return True, f"Ameaçada (MMA: {sigla})"

    status_icmbio = str(dados.get("status_icmbio") or "").strip()
    status_lower = status_icmbio.lower()
    if status_icmbio and not status_lower.startswith(("não ameaçada", "nao ameacada")):
        for sigla in ("CR (PEX)", "CR", "EN", "VU"):
            if f"({sigla})" in status_icmbio.upper():
                return True, f"Ameaçada (MMA: {sigla})"

    cites = str(dados.get("status_cites") or "").strip()
    if _RE_CITES_ANEXO_I.search(cites):
        return True, "CITES Anexo I"

    iucn = str(dados.get("iucn_status") or "").strip().upper()
    for sigla in ("CR", "EN", "VU"):
        if f"({sigla})" in iucn or iucn == sigla:
            return True, f"Ameaçada (IUCN: {sigla})"

    return False, ""


def _album_vazio() -> dict:
    return {"schema": VERSAO_SCHEMA, "figurinhas": []}


def carregar_album(pasta) -> dict:
    """Carrega o album.json local ou devolve um álbum vazio."""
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


def adicionar_figurinha(
    pasta,
    caminho_foto,
    dados: dict,
    nota: str = "",
    ocultar_municipio: bool = False,
    data_foto: Optional[str] = None,
) -> dict:
    """
    Otimiza a foto (WebP miniatura + HD sem GPS), salva na pasta local do álbum e atualiza
    ``album.json`` (deduplicando pelo hash da foto original).
    """
    pasta = Path(pasta)
    (pasta / "fotos" / "t").mkdir(parents=True, exist_ok=True)
    (pasta / "fotos" / "h").mkdir(parents=True, exist_ok=True)

    foto_id, thumb, hd = preparar_imagens_figurinha(caminho_foto)
    (pasta / "fotos" / "t" / f"{foto_id}.webp").write_bytes(thumb)
    (pasta / "fotos" / "h" / f"{foto_id}.webp").write_bytes(hd)

    album = carregar_album(pasta)
    figurinhas = album["figurinhas"]
    existente = next((f for f in figurinhas if f.get("id") == foto_id), None)
    numero = int(existente["numero"]) if existente else _proximo_numero(figurinhas)

    especial, motivo_especial = especie_especial(dados)
    item = {
        "id": foto_id,
        "numero": numero,
        "nome_cientifico": str(dados.get("nome_cientifico") or "").strip(),
        "nome_comum": limpar_campo(dados.get("nome_comum")),
        "nome_ingles": limpar_campo(dados.get("nome_ingles")),
        "familia": limpar_campo(dados.get("familia")),
        "ordem": limpar_campo(dados.get("ordem")),
        "rank": str(dados.get("rank") or "especie").strip(),
        "especial": especial,
        "motivo_especial": motivo_especial,
        "local": local_publico(dados, ocultar_municipio=ocultar_municipio),
        "data_foto": str(data_foto or "").strip(),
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
    dados_bytes = json.dumps(payload_album, ensure_ascii=False, indent=2).encode("utf-8")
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
    }
    arquivos.update(assets_marca)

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

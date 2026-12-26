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
  - ``album.json``: metadados públicos das figurinhas coladas
  - ``fotos/t/<id>.webp``: miniaturas (lado maior <= 440 px)
  - ``fotos/h/<id>.webp``: fotos HD (lado maior <= 1920 px)

As imagens exportadas nunca recebem dados EXIF nem coordenadas de GPS. O site gerado
funciona em smartphones, tablets, PCs e Smart TVs (navegação por setas/D-Pad e modo
apresentação/slideshow).

Sem Qt: funções puras testáveis offline.
"""

from __future__ import annotations

import hashlib
import html
import io
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

from PIL import Image, ImageOps

from core.paths import BASE_DIR

LADO_THUMB = 440
QUALIDADE_THUMB = 78
LADO_HD = 1920
QUALIDADE_HD = 84

VERSAO_SCHEMA = 1
ARQUIVO_ALBUM = "album.json"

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


def _montar_html(titulo: str, autor: str, noindex: bool) -> str:
    titulo_esc = html.escape(titulo or "Meu álbum de aves")
    autor_esc = html.escape(autor) if autor else ""
    meta_robots = '\n  <meta name="robots" content="noindex, nofollow">' if noindex else ""
    subtitulo = f"Coleção de {autor_esc}" if autor_esc else "Álbum online de figurinhas de aves"
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{titulo_esc} — iBirder Stamps</title>{meta_robots}
  <meta name="theme-color" content="#0F766E">
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='16' fill='%230F766E'/%3E%3Ctext x='32' y='42' font-family='sans-serif' font-size='28' font-weight='700' text-anchor='middle' fill='%23ffffff'%3EiB%3C/text%3E%3C/svg%3E">
  <link rel="manifest" href="manifest.webmanifest">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <header class="topo">
    <div class="marca">
      <div class="selo-marca" aria-hidden="true">iB</div>
      <div>
        <h1 id="titulo-album">{titulo_esc}</h1>
        <p id="subtitulo-album">{subtitulo}</p>
      </div>
    </div>
    <div class="acoes-topo">
      <span id="contador" class="contador" aria-live="polite">0 figurinhas</span>
      <button id="btn-slideshow" type="button" class="btn-acao" hidden>Apresentação</button>
      <button id="btn-tema" type="button" class="btn-acao" aria-label="Alternar tema claro e escuro">Tema</button>
    </div>
  </header>

  <main class="conteudo">
    <section id="estado-vazio" class="vazio" hidden>
      <h2>Seu álbum está pronto!</h2>
      <p>O espaço do <strong>iBirder Stamps</strong> foi criado com sucesso no servidor.</p>
      <p>Abra uma foto no iBirder e clique em <strong>Publicar no iBirder Stamps</strong> para colar sua primeira figurinha aqui.</p>
    </section>

    <section id="grade" class="grade" aria-label="Figurinhas do álbum"></section>
  </main>

  <div id="modal" class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-nome" hidden>
    <div class="modal-fundo" data-fechar="1"></div>
    <div class="modal-cartao">
      <button id="btn-fechar" type="button" class="btn-fechar" aria-label="Fechar">✕</button>
      <div class="modal-imagem-wrap">
        <img id="modal-img" alt="">
      </div>
      <div class="modal-info">
        <span id="modal-numero" class="numero"></span>
        <span id="modal-selo" class="badge-especial" hidden></span>
        <h2 id="modal-nome"></h2>
        <p id="modal-cientifico" class="cientifico"></p>
        <p id="modal-detalhes" class="detalhes"></p>
        <p id="modal-nota" class="nota" hidden></p>
        <div class="modal-nav">
          <button id="btn-ant" type="button" class="btn-acao">← Anterior</button>
          <button id="btn-prox" type="button" class="btn-acao">Próxima →</button>
        </div>
      </div>
    </div>
  </div>

  <footer class="rodape">
    Feito com iBirder Stamps
  </footer>
  <script src="app.js" defer></script>
</body>
</html>
"""


_CSS_ALBUM = """:root {
  --fundo: #f4f7f6;
  --superficie: #ffffff;
  --borda: #cbd5d3;
  --texto: #111827;
  --texto-sec: #4b5563;
  --teal: #0f766e;
  --teal-claro: #e3f2ef;
  --foco: #0f766e;
  --selo-fundo: #fef3c7;
  --selo-texto: #92400e;
}

@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"]) {
    --fundo: #0f1716;
    --superficie: #182321;
    --borda: #2e423f;
    --texto: #e5edeb;
    --texto-sec: #9db0ac;
    --teal: #3bb8a8;
    --teal-claro: #1f3532;
    --foco: #3bb8a8;
    --selo-fundo: #3d2e0b;
    --selo-texto: #fcd34d;
  }
}

:root[data-tema="escuro"] {
  --fundo: #0f1716;
  --superficie: #182321;
  --borda: #2e423f;
  --texto: #e5edeb;
  --texto-sec: #9db0ac;
  --teal: #3bb8a8;
  --teal-claro: #1f3532;
  --foco: #3bb8a8;
  --selo-fundo: #3d2e0b;
  --selo-texto: #fcd34d;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  font-family: "Figtree", "Segoe UI", system-ui, -apple-system, sans-serif;
  background: var(--fundo);
  color: var(--texto);
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.topo {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px max(20px, 4vw);
  background: var(--superficie);
  border-bottom: 1px solid var(--borda);
}

.marca { display: flex; align-items: center; gap: 12px; }
.selo-marca {
  width: 44px; height: 44px; border-radius: 12px;
  background: var(--teal); color: #ffffff;
  font-weight: 700; font-size: 18px;
  display: grid; place-items: center;
}
.marca h1 { margin: 0; font-size: 20px; line-height: 1.2; }
.marca p { margin: 2px 0 0; font-size: 13px; color: var(--texto-sec); }

.acoes-topo { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.contador {
  font-size: 13px; font-weight: 600;
  background: var(--teal-claro); color: var(--teal);
  padding: 6px 12px; border-radius: 999px;
}

.btn-acao, .btn-fechar {
  border: 1px solid var(--borda);
  background: var(--superficie);
  color: var(--texto);
  padding: 8px 14px;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
}
.btn-acao:focus-visible, .btn-fechar:focus-visible, .figurinha:focus-visible {
  outline: 3px solid var(--foco);
  outline-offset: 2px;
}

.conteudo {
  flex: 1;
  width: 100%;
  max-width: 1600px;
  margin: 0 auto;
  padding: 24px max(20px, 4vw);
}

.vazio {
  max-width: 560px;
  margin: 48px auto;
  padding: 32px;
  background: var(--superficie);
  border: 1px solid var(--borda);
  border-radius: 16px;
  text-align: center;
}
.vazio h2 { margin-top: 0; color: var(--teal); }
.vazio p { color: var(--texto-sec); line-height: 1.5; }

.grade {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 18px;
}

.figurinha {
  background: var(--superficie);
  border: 2px solid var(--borda);
  border-radius: 14px;
  overflow: hidden;
  padding: 0;
  text-align: left;
  cursor: pointer;
  color: inherit;
  display: flex;
  flex-direction: column;
  transition: transform 0.15s ease, border-color 0.15s ease;
}
.figurinha:hover { transform: translateY(-2px); border-color: var(--teal); }
.figurinha.especial { border-color: #d97706; }

.foto-wrap {
  aspect-ratio: 1 / 1;
  background: var(--teal-claro);
  position: relative;
  overflow: hidden;
}
.foto-wrap img { width: 100%; height: 100%; object-fit: cover; display: block; }
.numero-badge {
  position: absolute; top: 8px; left: 8px;
  background: rgba(17, 24, 39, 0.78); color: #ffffff;
  font-size: 12px; font-weight: 700; padding: 3px 8px; border-radius: 999px;
}
.estrela-badge {
  position: absolute; top: 8px; right: 8px;
  background: var(--selo-fundo); color: var(--selo-texto);
  font-size: 12px; font-weight: 700; padding: 3px 8px; border-radius: 999px;
}
.legenda { padding: 12px; }
.legenda .comum { font-weight: 700; font-size: 15px; margin: 0 0 2px; }
.legenda .cientifico { font-style: italic; font-size: 13px; color: var(--texto-sec); margin: 0; }
.legenda .meta { font-size: 12px; color: var(--texto-sec); margin: 6px 0 0; }

.modal {
  position: fixed; inset: 0; z-index: 50;
  display: grid; place-items: center; padding: max(16px, 3vw);
}
.modal[hidden] { display: none; }
.modal-fundo { position: absolute; inset: 0; background: rgba(0, 0, 0, 0.76); }
.modal-cartao {
  position: relative; z-index: 1;
  background: var(--superficie);
  border: 1px solid var(--borda);
  border-radius: 16px;
  max-width: 1100px; width: 100%; max-height: 92vh;
  overflow: auto;
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(240px, 1fr);
}
.modal-imagem-wrap {
  background: #0b1211; display: grid; place-items: center; min-height: 280px;
}
.modal-imagem-wrap img { max-width: 100%; max-height: 82vh; object-fit: contain; display: block; }
.modal-info { padding: 24px; display: flex; flex-direction: column; gap: 10px; }
.modal-info h2 { margin: 0; font-size: 22px; }
.cientifico { font-style: italic; color: var(--texto-sec); margin: 0; }
.detalhes, .nota { margin: 0; font-size: 14px; line-height: 1.5; color: var(--texto-sec); }
.numero { font-size: 13px; font-weight: 700; color: var(--teal); }
.badge-especial {
  align-self: flex-start;
  background: var(--selo-fundo); color: var(--selo-texto);
  font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 999px;
}
.modal-nav { margin-top: auto; display: flex; gap: 8px; padding-top: 12px; }
.btn-fechar { position: absolute; top: 12px; right: 12px; z-index: 2; padding: 6px 10px; }

.rodape {
  text-align: center; padding: 14px; font-size: 12px; color: var(--texto-sec);
  border-top: 1px solid var(--borda);
}

@media (max-width: 780px) {
  .modal-cartao { grid-template-columns: 1fr; }
}

@media (min-width: 1600px) {
  .conteudo { padding: 48px 5vw; }
  .grade { grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 24px; }
  .marca h1 { font-size: 26px; }
}
"""


_JS_ALBUM = """(function () {
  var figurinhas = [];
  var indiceAtual = -1;
  var timerSlide = null;
  var ultimoFoco = null;

  var grade = document.getElementById("grade");
  var vazio = document.getElementById("estado-vazio");
  var contador = document.getElementById("contador");
  var modal = document.getElementById("modal");
  var modalImg = document.getElementById("modal-img");
  var modalNumero = document.getElementById("modal-numero");
  var modalSelo = document.getElementById("modal-selo");
  var modalNome = document.getElementById("modal-nome");
  var modalCientifico = document.getElementById("modal-cientifico");
  var modalDetalhes = document.getElementById("modal-detalhes");
  var modalNota = document.getElementById("modal-nota");
  var btnSlideshow = document.getElementById("btn-slideshow");
  var btnTema = document.getElementById("btn-tema");

  function fmtNumero(n) {
    return "#" + String(n || 0).padStart(3, "0");
  }

  function fmtData(s) {
    var m = /^(\\d{4})-(\\d{2})-(\\d{2})/.exec(String(s || ""));
    return m ? (m[3] + "/" + m[2] + "/" + m[1]) : String(s || "").slice(0, 10);
  }

  function fmtLocal(local) {
    if (!local) return "";
    var partes = [];
    if (local.municipio) partes.push(local.municipio);
    if (local.estado) partes.push(local.estado);
    if (local.bioma) partes.push(local.bioma);
    return partes.join(" · ");
  }

  function abrirModal(idx) {
    if (!figurinhas.length) return;
    if (modal.hidden) ultimoFoco = document.activeElement;
    indiceAtual = (idx + figurinhas.length) % figurinhas.length;
    var f = figurinhas[indiceAtual];
    modalImg.src = f.hd || f.thumb;
    modalImg.alt = f.nome_comum || f.nome_cientifico || "Ave";
    modalNumero.textContent = "Figurinha " + fmtNumero(f.numero);
    if (f.especial && f.motivo_especial) {
      modalSelo.textContent = f.motivo_especial;
      modalSelo.hidden = false;
    } else {
      modalSelo.hidden = true;
    }
    modalNome.textContent = f.nome_comum || f.nome_cientifico || "Espécie";
    modalCientifico.textContent = f.nome_cientifico || "";
    var detalhes = [];
    if (f.familia) detalhes.push("Família: " + f.familia);
    var local = fmtLocal(f.local);
    if (local) detalhes.push(local);
    if (f.data_foto) detalhes.push("Data: " + fmtData(f.data_foto));
    modalDetalhes.textContent = detalhes.join(" · ");
    if (f.nota) {
      modalNota.textContent = f.nota;
      modalNota.hidden = false;
    } else {
      modalNota.hidden = true;
    }
    modal.hidden = false;
  }

  function fecharModal() {
    modal.hidden = true;
    pararSlideshow();
    if (ultimoFoco && ultimoFoco.focus) ultimoFoco.focus();
  }

  function pararSlideshow() {
    if (timerSlide) {
      clearInterval(timerSlide);
      timerSlide = null;
      btnSlideshow.textContent = "Apresentação";
    }
  }

  function alternarSlideshow() {
    if (timerSlide) {
      pararSlideshow();
      return;
    }
    if (!figurinhas.length) return;
    abrirModal(indiceAtual >= 0 ? indiceAtual : 0);
    btnSlideshow.textContent = "Parar";
    timerSlide = setInterval(function () {
      abrirModal(indiceAtual + 1);
    }, 5000);
  }

  function renderizar() {
    grade.innerHTML = "";
    contador.textContent = figurinhas.length + (figurinhas.length === 1 ? " figurinha" : " figurinhas");
    vazio.hidden = figurinhas.length > 0;
    btnSlideshow.hidden = figurinhas.length === 0;
    figurinhas.forEach(function (f, idx) {
      var card = document.createElement("button");
      card.type = "button";
      card.className = "figurinha" + (f.especial ? " especial" : "");
      card.addEventListener("click", function () { abrirModal(idx); });

      var wrap = document.createElement("div");
      wrap.className = "foto-wrap";
      var img = document.createElement("img");
      img.src = f.thumb;
      img.loading = "lazy";
      img.alt = f.nome_comum || f.nome_cientifico || "Ave";
      wrap.appendChild(img);

      var badge = document.createElement("span");
      badge.className = "numero-badge";
      badge.textContent = fmtNumero(f.numero);
      wrap.appendChild(badge);

      if (f.especial) {
        var estrela = document.createElement("span");
        estrela.className = "estrela-badge";
        estrela.textContent = "Especial";
        wrap.appendChild(estrela);
      }

      var leg = document.createElement("div");
      leg.className = "legenda";
      var comum = document.createElement("p");
      comum.className = "comum";
      comum.textContent = f.nome_comum || f.nome_cientifico || "Espécie";
      leg.appendChild(comum);
      if (f.nome_cientifico) {
        var sci = document.createElement("p");
        sci.className = "cientifico";
        sci.textContent = f.nome_cientifico;
        leg.appendChild(sci);
      }
      var loc = fmtLocal(f.local);
      if (loc) {
        var meta = document.createElement("p");
        meta.className = "meta";
        meta.textContent = loc;
        leg.appendChild(meta);
      }

      card.appendChild(wrap);
      card.appendChild(leg);
      grade.appendChild(card);
    });
  }

  document.getElementById("btn-fechar").addEventListener("click", fecharModal);
  document.querySelector(".modal-fundo").addEventListener("click", fecharModal);
  document.getElementById("btn-ant").addEventListener("click", function () { abrirModal(indiceAtual - 1); });
  document.getElementById("btn-prox").addEventListener("click", function () { abrirModal(indiceAtual + 1); });
  btnSlideshow.addEventListener("click", alternarSlideshow);
  btnTema.addEventListener("click", function () {
    var atual = document.documentElement.getAttribute("data-tema");
    document.documentElement.setAttribute("data-tema", atual === "escuro" ? "claro" : "escuro");
  });

  document.addEventListener("keydown", function (ev) {
    if (modal.hidden) return;
    if (ev.key === "Escape") fecharModal();
    if (ev.key === "ArrowLeft") abrirModal(indiceAtual - 1);
    if (ev.key === "ArrowRight") abrirModal(indiceAtual + 1);
  });

  fetch("dados/album.json")
    .then(function (r) { return r.json(); })
    .then(function (dados) {
      figurinhas = Array.isArray(dados.figurinhas) ? dados.figurinhas : [];
      renderizar();
    })
    .catch(function () {
      vazio.hidden = false;
    });
})();
"""


def _montar_manifest(titulo: str) -> str:
    return json.dumps(
        {
            "name": titulo or "iBirder Stamps",
            "short_name": "Stamps",
            "start_url": ".",
            "display": "standalone",
            "background_color": "#f4f7f6",
            "theme_color": "#0F766E",
        },
        ensure_ascii=False,
        indent=2,
    )


def gerar_arquivos_album(
    pasta,
    titulo: str = "Meu álbum de aves",
    autor: str = "",
    noindex: bool = True,
) -> Dict[str, bytes]:
    """
    Monta o bundle estático completo do iBirder Stamps em memória (chaves iniciando com '/'),
    pronto para publicação na Cloudflare Workers Static Assets.
    """
    pasta = Path(pasta)
    album = carregar_album(pasta)
    payload_album = {
        "schema": VERSAO_SCHEMA,
        "titulo": titulo or "Meu álbum de aves",
        "autor": autor or "",
        "atualizado_em": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "figurinhas": album.get("figurinhas", []),
    }

    arquivos: Dict[str, bytes] = {
        "/index.html": _montar_html(titulo, autor, noindex).encode("utf-8"),
        "/styles.css": _CSS_ALBUM.encode("utf-8"),
        "/app.js": _JS_ALBUM.encode("utf-8"),
        "/manifest.webmanifest": _montar_manifest(titulo).encode("utf-8"),
        "/dados/album.json": json.dumps(payload_album, ensure_ascii=False, indent=2).encode("utf-8"),
    }

    for fig in payload_album["figurinhas"]:
        for chave in ("thumb", "hd"):
            rel = str(fig.get(chave) or "").lstrip("/")
            if not rel:
                continue
            caminho_img = pasta / rel
            if caminho_img.is_file():
                arquivos[f"/{rel}"] = caminho_img.read_bytes()

    return arquivos

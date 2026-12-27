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
Templates web estáticos do iBirder Stamps (HTML5 + CSS3 + JS).

Reproduz fielmente os 5 mockups aprovados de capa (com as fotografias padrão das aves
embarcadas em ``assets/capas/`` e substituição opcional por 1–3 fotos próprias ou figurinhas),
e inclui a Segunda Página ``Explorar álbum`` (busca autocompletável WAI-ARIA 1.2 + 6 cards
em modo Limpo P1 ou Fotos P2 + drill-downs + mapa vetorial offline dos 6 biomas do Brasil
com pinos exatos e círculos aproximados para espécies protegidas).

Sem Qt: strings puras testáveis offline.
"""

from __future__ import annotations

import html
import json

_FAVICON_INLINE = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='16' fill='%230F766E'/%3E"
    "%3Ctext x='32' y='42' font-family='sans-serif' font-size='28' font-weight='700' "
    "text-anchor='middle' fill='%23ffffff'%3EiB%3C/text%3E%3C/svg%3E"
)


def montar_html(
    titulo: str,
    autor: str,
    noindex: bool,
    capa_estilo: str = "mosaico",
    usar_icone_svg: bool = True,
    versao_css: str = "",
    versao_js: str = "",
    versao_dados: str = "",
) -> str:
    """Gera o index.html completo do álbum estático iBirder Stamps com anti-cache."""
    titulo_limpo = titulo or "Meu álbum de aves"
    titulo_esc = html.escape(titulo_limpo)
    autor_esc = html.escape(autor) if autor else ""
    meta_robots = '\n  <meta name="robots" content="noindex, nofollow">' if noindex else ""
    subtitulo = f"Coleção de {autor_esc}" if autor_esc else "Álbum online de figurinhas de aves"
    icone = "assets/marca/ibirder_simbolo.svg" if usar_icone_svg else _FAVICON_INLINE
    estilo_esc = html.escape(capa_estilo or "mosaico")
    q_css = f"?v={html.escape(versao_css)}" if versao_css else ""
    q_js = f"?v={html.escape(versao_js)}" if versao_js else ""
    attr_versao = f' data-versao="{html.escape(versao_dados)}"' if versao_dados else ""
    return f"""<!doctype html>
<html lang="pt-BR" data-capa="{estilo_esc}" data-visao="capa"{attr_versao}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{titulo_esc} — iBirder Stamps</title>{meta_robots}
  <meta name="description" content="{titulo_esc} — álbum online de figurinhas de aves criado com o iBirder Stamps.">
  <meta name="theme-color" content="#0F766E">
  <link rel="icon" type="image/svg+xml" href="{icone}">
  <link rel="manifest" href="manifest.webmanifest">
  <link rel="stylesheet" href="styles.css{q_css}">
</head>
<body>
  <div id="capa" class="capa-raiz" data-titulo="{titulo_esc}" data-autor="{autor_esc}" data-subtitulo="{subtitulo}" aria-label="Capa do álbum"></div>

  <section id="explorar" class="explorar" aria-label="Explorar álbum"></section>
  <section id="taxonomia" class="taxonomia-raiz" aria-label="Taxonomia — Famílias de aves"></section>
  <section id="familia" class="familia-raiz" aria-label="Página da família"></section>

  <main id="catalogo" class="catalogo" aria-label="Figurinhas do álbum">
    <header id="album-barra-topo" class="album-barra-topo">
      <div id="album-marca-slot"></div>
      <div class="album-acoes-barra">
        <button id="btn-voltar-explorar" type="button" class="btn btn-fantasma btn-voltar-capa">← Explorar</button>
        <button id="btn-voltar-capa" type="button" class="btn btn-fantasma btn-voltar-capa">Capa</button>
        <div id="album-controles-slot"></div>
      </div>
    </header>

    <nav id="breadcrumb-grade" class="breadcrumb" aria-label="Caminho de navegação" hidden></nav>

    <div id="catalogo-cabecalho" class="catalogo-topo">
      <div class="catalogo-titulo-wrap">
        <h1 id="titulo-grade" class="catalogo-titulo" tabindex="-1">Álbum de figurinhas</h1>
        <span id="contador" class="contador" aria-live="polite">0 figurinhas</span>
        <span id="filtro-ativo-chip" class="filtro-ativo-chip" hidden></span>
      </div>
      <div class="catalogo-acoes">
        <button id="btn-ir-explorar-grade" type="button" class="btn btn-secundario btn-compacto">Buscar e explorar</button>
        <button id="btn-slideshow" type="button" class="btn btn-secundario btn-compacto" hidden>Apresentação</button>
      </div>
    </div>

    <div id="barra-filtros-externa" class="barra-filtros">
      <nav id="filtros" class="capitulos" aria-label="Capítulos e filtros do álbum"></nav>
      <div id="busca-wrap" class="busca-wrap" hidden>
        <input id="campo-busca" type="search" placeholder="Filtrar nesta grade..." aria-label="Filtrar figurinhas nesta grade">
      </div>
    </div>

    <section id="estado-vazio" class="vazio" hidden>
      <img class="vazia-simbolo logo-claro" src="assets/marca/ibirder_simbolo.svg" alt="" aria-hidden="true">
      <img class="vazia-simbolo logo-escuro" src="assets/marca/ibirder_simbolo_escuro.svg" alt="" aria-hidden="true">
      <h2>Seu álbum está pronto!</h2>
      <p>O espaço do <strong>iBirder Stamps</strong> foi criado com sucesso no servidor.</p>
      <p>Abra uma foto no iBirder e clique em <strong>Publicar no iBirder Stamps</strong> para colar sua primeira figurinha aqui.</p>
    </section>

    <section id="grade" class="grade" aria-label="Grade de figurinhas"></section>
    <div id="carregar-mais-wrap" class="carregar-mais-wrap" hidden>
      <button id="btn-carregar-mais" type="button" class="btn btn-secundario">Carregar mais figurinhas</button>
    </div>

    <p id="sem-resultados" class="sem-resultados" hidden>Nenhuma figurinha encontrada para este filtro.</p>
  </main>

  <div id="menu-capa" class="menu-capa" role="menu" aria-label="Escolher estilo da capa" hidden></div>
  <div id="status-anuncio" class="sr-only" aria-live="polite"></div>

  <div id="modal" class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-nome" hidden>
    <div class="modal-fundo" data-fechar="1"></div>
    <div class="modal-cartao">
      <button id="btn-fechar" type="button" class="btn-fechar" aria-label="Fechar detalhes">✕</button>
      <div class="modal-imagem-wrap">
        <img id="modal-img" alt="">
      </div>
      <div class="modal-info">
        <span id="modal-numero" class="numero"></span>
        <div id="modal-selos" class="modal-selos" hidden></div>
        <h2 id="modal-nome"></h2>
        <p id="modal-cientifico" class="cientifico"></p>
        <p id="modal-taxonomia" class="detalhes" hidden></p>
        <p id="modal-detalhes" class="detalhes"></p>
        <p id="modal-conservacao" class="detalhes" hidden></p>
        <a id="modal-mapa-link" class="modal-mapa-link" href="#" target="_blank" rel="noopener noreferrer" hidden>Ver ponto no OpenStreetMap ↗</a>
        <p id="modal-nota" class="nota" hidden></p>
        <div class="modal-nav">
          <button id="btn-ant" type="button" class="btn btn-secundario btn-compacto">← Anterior</button>
          <button id="btn-prox" type="button" class="btn btn-secundario btn-compacto">Próxima →</button>
        </div>
      </div>
    </div>
  </div>

  <div id="apresentacao" class="apresentacao" role="dialog" aria-modal="true" aria-label="Modo apresentação em tela cheia" hidden>
    <div class="apres-topo">
      <div class="marca-wrap">
        <img class="marca-logo" src="assets/marca/ibirder_lockup_horizontal_1cor_branco.svg" alt="iBirder">
        <span class="marca-divisor" aria-hidden="true"></span>
        <span class="marca-modulo">Stamps</span>
      </div>
      <div class="apres-controles-topo">
        <span id="apres-contador" class="apres-contador" aria-live="polite">1 / 1</span>
        <button id="apres-fechar" type="button" class="btn apres-btn" aria-label="Fechar apresentação">Fechar</button>
      </div>
    </div>
    <div class="apres-palco">
      <img id="apres-img" alt="">
    </div>
    <div class="apres-rodape">
      <div class="apres-legenda">
        <span id="apres-num" class="selo-num"></span>
        <strong id="apres-nome"></strong>
        <span id="apres-sci" class="cientifico"></span>
        <span id="apres-local" class="apres-local"></span>
      </div>
      <div class="apres-nav">
        <button id="apres-ant" type="button" class="btn apres-btn" aria-label="Foto anterior">← Anterior</button>
        <button id="apres-pausa" type="button" class="btn apres-btn-primario">Pausar</button>
        <button id="apres-prox" type="button" class="btn apres-btn" aria-label="Próxima foto">Próxima →</button>
      </div>
    </div>
  </div>

  <footer id="rodape-global" class="rodape">
    <span>{titulo_esc} · Proteção ativa em espécies ameaçadas</span>
    <span>Feito com iBirder Stamps</span>
  </footer>
  <script src="app.js{q_js}" defer></script>
</body>
</html>
"""


CSS_ALBUM = """@font-face {
  font-family: "Figtree";
  src: url("assets/Figtree-VariableFont_wght.ttf") format("truetype");
  font-weight: 300 900;
  font-display: swap;
}

:root {
  --bg: #F4F6F5;
  --bg-studio: #ECEEEB;
  --surface: #FFFFFF;
  --surface-alt: #EDF1EF;
  --border: #C4D0CA;
  --border-ctrl: #8D9E96;
  --border-subtle: #E3E9E6;
  --text: #111827;
  --text-sec: #4B5563;
  --text-muted: #55606B;
  --teal: #0F766E;
  --teal-hover: #0B5E58;
  --teal-soft: #E1F2EF;
  --on-teal: #FFFFFF;
  --focus: #0F766E;
  --focus-on-primary: #111827;
  --special-bg: #FEF3C7;
  --special-text: #854D0E;
  --special-border: #D97706;
  --mark-bg: #CCFBF1;
  --mark-text: #0F4F49;
  --bioma-base: #E2ECE8;
  --bioma-ativo: #9FD9D0;
  --bioma-hover: #52B8AA;
  --bioma-stroke: #FFFFFF;
  --shadow-soft: 0 20px 50px -24px rgba(17, 24, 39, 0.16), 0 4px 14px -6px rgba(17, 24, 39, 0.08);
  --shadow-card: 0 14px 32px -16px rgba(17, 24, 39, 0.18), 0 2px 8px -2px rgba(17, 24, 39, 0.08);
  --radius-sm: 10px;
  --radius-md: 16px;
  --radius-lg: 22px;
  --font: "Figtree", "Segoe UI", system-ui, -apple-system, sans-serif;
}

@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"]) {
    --bg: #0E1514;
    --bg-studio: #0A100F;
    --surface: #16211F;
    --surface-alt: #1C2A28;
    --border: #2B3D3A;
    --border-ctrl: #5E7773;
    --border-subtle: #22312E;
    --text: #E5EDEB;
    --text-sec: #B2C4C0;
    --text-muted: #98ADA9;
    --teal: #3BB8A8;
    --teal-hover: #53C8B9;
    --teal-soft: #1B3330;
    --on-teal: #081210;
    --focus: #6EE7D8;
    --focus-on-primary: #FFFFFF;
    --special-bg: #362808;
    --special-text: #FCD34D;
    --special-border: #D99A2B;
    --mark-bg: #1B433E;
    --mark-text: #99F6E4;
    --bioma-base: #1E2F2C;
    --bioma-ativo: #1E5D55;
    --bioma-hover: #2E8A7E;
    --bioma-stroke: #0E1514;
    --shadow-soft: 0 24px 60px -20px rgba(0, 0, 0, 0.55), 0 6px 18px -6px rgba(0, 0, 0, 0.4);
    --shadow-card: 0 18px 40px -14px rgba(0, 0, 0, 0.55), 0 4px 12px -4px rgba(0, 0, 0, 0.35);
  }
}

:root[data-tema="escuro"] {
  --bg: #0E1514;
  --bg-studio: #0A100F;
  --surface: #16211F;
  --surface-alt: #1C2A28;
  --border: #2B3D3A;
  --border-ctrl: #5E7773;
  --border-subtle: #22312E;
  --text: #E5EDEB;
  --text-sec: #B2C4C0;
  --text-muted: #98ADA9;
  --teal: #3BB8A8;
  --teal-hover: #53C8B9;
  --teal-soft: #1B3330;
  --on-teal: #081210;
  --focus: #6EE7D8;
  --focus-on-primary: #FFFFFF;
  --special-bg: #362808;
  --special-text: #FCD34D;
  --special-border: #D99A2B;
  --mark-bg: #1B433E;
  --mark-text: #99F6E4;
  --bioma-base: #1E2F2C;
  --bioma-ativo: #1E5D55;
  --bioma-hover: #2E8A7E;
  --bioma-stroke: #0E1514;
  --shadow-soft: 0 24px 60px -20px rgba(0, 0, 0, 0.55), 0 6px 18px -6px rgba(0, 0, 0, 0.4);
  --shadow-card: 0 18px 40px -14px rgba(0, 0, 0, 0.55), 0 4px 12px -4px rgba(0, 0, 0, 0.35);
}

*, *::before, *::after { box-sizing: border-box; }

html, body {
  margin: 0;
  padding: 0;
  font-family: var(--font);
  background: var(--bg);
  color: var(--text);
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}

body {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  overflow-x: hidden;
}

img { display: block; max-width: 100%; }
button, a, input { font-family: inherit; color: inherit; }

button:focus-visible,
a:focus-visible,
input:focus-visible,
[tabindex]:focus-visible {
  outline: 3px solid var(--focus);
  outline-offset: 3px;
}

.btn-primario:focus-visible,
.btn-foto-primario:focus-visible,
.apres-btn-primario:focus-visible {
  outline: 3px solid var(--focus-on-primary);
  outline-offset: 3px;
}

.cientifico { font-style: italic; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; }

/* Controle de visibilidade Capa x Explorar x Taxonomia x Família x Grade */
:root[data-visao="capa"]:not([data-capa="galeria"]) #explorar,
:root[data-visao="capa"]:not([data-capa="galeria"]) #taxonomia,
:root[data-visao="capa"]:not([data-capa="galeria"]) #familia,
:root[data-visao="capa"]:not([data-capa="galeria"]) #catalogo,
:root[data-visao="capa"]:not([data-capa="galeria"]) #rodape-global {
  display: none;
}
:root[data-visao="explorar"] #capa,
:root[data-visao="explorar"] #taxonomia,
:root[data-visao="explorar"] #familia,
:root[data-visao="explorar"] #catalogo {
  display: none;
}
:root[data-visao="taxonomia"] #capa,
:root[data-visao="taxonomia"] #explorar,
:root[data-visao="taxonomia"] #familia,
:root[data-visao="taxonomia"] #catalogo {
  display: none;
}
:root[data-visao="familia"] #capa,
:root[data-visao="familia"] #explorar,
:root[data-visao="familia"] #taxonomia,
:root[data-visao="familia"] #catalogo {
  display: none;
}
:root[data-visao="grade"]:not([data-capa="galeria"]) #capa,
:root[data-visao="grade"] #explorar,
:root[data-visao="grade"] #taxonomia,
:root[data-visao="grade"] #familia {
  display: none;
}
:root[data-capa="galeria"][data-visao="capa"] #explorar,
:root[data-capa="galeria"][data-visao="capa"] #taxonomia,
:root[data-capa="galeria"][data-visao="capa"] #familia {
  display: none;
}
:root[data-capa="galeria"][data-visao="capa"] #album-barra-topo,
:root[data-capa="galeria"][data-visao="capa"] #catalogo-cabecalho,
:root[data-capa="galeria"][data-visao="capa"] #barra-filtros-externa,
:root[data-capa="galeria"][data-visao="capa"] #breadcrumb-grade,
:root[data-capa="galeria"][data-visao="capa"] #rodape-global {
  display: none;
}
:root[data-capa="galeria"][data-visao="grade"] #capa {
  display: none;
}

/* Troca de logo conforme o modo (claro/escuro) */
:root .logo-escuro { display: none; }
:root .logo-claro { display: block; }
@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"]) .logo-claro { display: none; }
  :root:not([data-tema="claro"]) .logo-escuro { display: block; }
}
:root[data-tema="escuro"] .logo-claro { display: none; }
:root[data-tema="escuro"] .logo-escuro { display: block; }

/* Marca oficial iBirder + divisor com respiro */
.marca-wrap {
  display: inline-flex;
  align-items: center;
  gap: 16px;
  padding: 4px 2px;
  text-decoration: none;
  flex-shrink: 0;
}
.marca-logo { width: 176px; height: auto; display: block; user-select: none; }
.marca-divisor { width: 1px; height: 22px; background: var(--border); flex-shrink: 0; }
.marca-modulo { font-size: 14px; font-weight: 600; letter-spacing: 0.01em; color: var(--teal); white-space: nowrap; }

.topo-controles { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.acoes { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; }

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 44px;
  padding: 0 20px;
  border-radius: var(--radius-sm);
  font-size: 15px;
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
  border: 1px solid transparent;
  transition: background-color 0.18s ease, border-color 0.18s ease, transform 0.15s ease, color 0.18s ease;
  white-space: nowrap;
}
.btn:hover { transform: translateY(-1px); }
.btn-compacto { min-height: 40px; padding: 0 14px; font-size: 14px; }
.btn-primario { background: var(--teal); color: var(--on-teal); }
.btn-primario:hover { background: var(--teal-hover); }
.btn-secundario { background: var(--surface); color: var(--text); border-color: var(--border-ctrl); }
.btn-secundario:hover { background: var(--surface-alt); border-color: var(--text-sec); }
.btn-fantasma {
  background: transparent;
  color: var(--text-sec);
  border-color: var(--border-ctrl);
  min-height: 38px;
  padding: 0 13px;
  font-size: 13px;
  font-weight: 600;
  border-radius: 999px;
}
.btn-fantasma:hover { color: var(--text); border-color: var(--text-sec); background: var(--surface); }

.btn-icone { display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; }
.btn-icone svg { width: 15px; height: 15px; display: block; }

.selo-especial {
  display: inline-flex;
  align-items: center;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  background: var(--special-bg);
  color: var(--special-text);
  border: 1px solid var(--special-border);
}
.selo-capa {
  display: inline-flex;
  align-items: center;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  background: var(--teal-soft);
  color: var(--teal);
}
.selo-num {
  display: inline-flex;
  align-items: center;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  background: rgba(17, 24, 39, 0.78);
  color: #FFFFFF;
}
.selo-gps {
  display: inline-flex;
  align-items: center;
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  background: rgba(15, 118, 110, 0.9);
  color: #FFFFFF;
}

.progresso-linha {
  width: 100%;
  height: 6px;
  border-radius: 999px;
  background: var(--surface-alt);
  overflow: hidden;
  border: 1px solid var(--border-subtle);
}
.progresso-barra { height: 100%; border-radius: 999px; background: var(--teal); }

/* ==================================================================
   m1 — CADERNO DE CAMPO (fiel a m1_caderno_campo.html)
   ================================================================== */
.capa-caderno { display: flex; min-height: 100vh; }
.lombada { width: 6px; background: var(--teal); flex-shrink: 0; }
.caderno-pagina {
  flex: 1;
  max-width: 1920px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  padding: clamp(24px, 3.6vw, 48px) clamp(24px, 4.2vw, 68px);
  gap: clamp(18px, 2.6vw, 32px);
}
.caderno-topo { display: flex; align-items: center; justify-content: space-between; gap: 12px; width: 100%; }
.caderno-topo .marca-logo { width: 184px; }
.caderno-miolo {
  flex: 1;
  display: grid;
  grid-template-columns: minmax(0, 45fr) minmax(0, 55fr);
  align-items: center;
  gap: clamp(24px, 4.2vw, 64px);
}
.caderno-editorial { display: flex; flex-direction: column; justify-content: center; max-width: 480px; }
.sobtitulo { margin: 0 0 12px; font-size: 13px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; color: var(--teal); }
.capa-caderno h1 { margin: 0; font-size: clamp(38px, 4.6vw, 64px); line-height: 1.04; letter-spacing: -0.025em; font-weight: 700; }
.caderno-autor { margin: 14px 0 0; font-size: clamp(16px, 1.5vw, 20px); color: var(--text-sec); font-weight: 500; }
.caderno-desc { margin: 22px 0 0; font-size: 15px; line-height: 1.6; color: var(--text-sec); max-width: 420px; }
.caderno-metricas {
  margin: 26px 0 30px;
  padding: 16px 0;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 10px 20px;
  font-size: 15px;
  color: var(--text-sec);
}
.caderno-metricas strong { color: var(--text); font-variant-numeric: tabular-nums; font-weight: 700; }
.caderno-metricas .sep { color: var(--border); }
.caderno-rodape {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--text-muted);
}
.caderno-moldura {
  margin: 0;
  background: var(--surface);
  padding: 14px 14px 16px;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-subtle);
  box-shadow: var(--shadow-soft);
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.caderno-foto-wrap { border-radius: 14px; overflow: hidden; aspect-ratio: 4 / 3; background: var(--surface-alt); }
.caderno-foto-wrap img { width: 100%; height: 100%; object-fit: cover; object-position: 52% 28%; }
.caderno-legenda { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 0 4px; flex-wrap: wrap; }
.caderno-legenda-texto { font-size: 13px; color: var(--text-sec); }
.caderno-legenda-texto strong { color: var(--text); font-weight: 600; }

/* ==================================================================
   m2 — MOSAICO DE FIGURINHAS (fiel a m2_mosaico_figurinhas.html)
   ================================================================== */
.capa-mosaico {
  max-width: 1440px;
  margin: 0 auto;
  padding: clamp(18px, 2.4vw, 32px) clamp(20px, 4vw, 64px);
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 20px;
  width: 100%;
}
.capa-mosaico .topo { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.mosaico-hero { display: grid; grid-template-columns: minmax(0, 44fr) minmax(0, 56fr); align-items: center; gap: clamp(28px, 4.5vw, 72px); }
.mosaico-texto { max-width: 480px; }
.capa-mosaico h1 { margin: 0; font-size: clamp(38px, 4.6vw, 64px); line-height: 1.04; letter-spacing: -0.025em; font-weight: 700; }
.mosaico-autor { margin: 12px 0 0; font-size: clamp(16px, 1.5vw, 20px); color: var(--text-sec); font-weight: 500; }
.progresso-bloco { margin: 26px 0 28px; display: flex; flex-direction: column; gap: 10px; max-width: 410px; }
.progresso-topo { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; font-size: 14px; color: var(--text-sec); }
.progresso-topo strong { color: var(--text); font-weight: 700; font-variant-numeric: tabular-nums; }
.progresso-pct { font-weight: 700; color: var(--teal); font-variant-numeric: tabular-nums; }
.progresso-extra { font-size: 13px; color: var(--text-muted); }

.mosaico-grade {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: clamp(12px, 1.4vw, 18px);
  align-items: stretch;
  max-width: 620px;
  width: 100%;
  justify-self: end;
}
.fig-m2 {
  background: var(--surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 8px 8px 12px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 9px;
  color: inherit;
  text-align: left;
  transition: transform 0.2s ease;
}
button.fig-m2 { cursor: pointer; }
.fig-m2:hover { transform: translateY(-2px); }
.fig-m2.especial { border-color: var(--special-border); }
.fig-m2-foto { position: relative; border-radius: 10px; overflow: hidden; aspect-ratio: 4 / 3; background: var(--surface-alt); }
.fig-m2-foto img { width: 100%; height: 100%; object-fit: cover; object-position: center 25%; }
.fig-m2-badges { position: absolute; inset: 8px 8px auto 8px; display: flex; justify-content: space-between; align-items: center; gap: 6px; }
.fig-m2-info { padding: 0 4px; }
.fig-m2-nome { margin: 0; font-size: 14px; font-weight: 700; color: var(--text); line-height: 1.25; }
.fig-m2-sci { margin: 2px 0 0; font-size: 12px; color: var(--text-sec); font-style: italic; }

.fig-vazia {
  background: transparent;
  border: 2px dashed var(--border);
  border-radius: var(--radius-md);
  padding: 18px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 8px;
  color: var(--text-muted);
  min-height: 180px;
}
.vazia-simbolo { width: 44px; height: 44px; opacity: 0.42; }
.vazia-num { font-size: 14px; font-weight: 700; color: var(--text-sec); font-variant-numeric: tabular-nums; }
.vazia-texto { font-size: 12px; max-width: 190px; line-height: 1.4; }
.mosaico-rodape {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--text-muted);
  border-top: 1px solid var(--border-subtle);
  padding-top: 16px;
}

/* ==================================================================
   m3 — VITRINE FOTOGRÁFICA (EXATA a m3_vitrine_fotografica.html)
   ================================================================== */
.capa-vitrine {
  position: relative;
  min-height: 100vh;
  width: 100%;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background: #0B1211;
  color: #F3F7F6;
}
.vitrine-fundo { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 66% 30%; z-index: 0; }
.vitrine-scrim {
  position: absolute;
  inset: 0;
  z-index: 1;
  background:
    linear-gradient(180deg, rgba(8, 14, 13, 0.56) 0%, rgba(8, 14, 13, 0.0) 26%),
    linear-gradient(90deg, rgba(8, 14, 13, 0.84) 0%, rgba(8, 14, 13, 0.58) 38%, rgba(8, 14, 13, 0.08) 68%, rgba(8, 14, 13, 0.0) 100%),
    linear-gradient(0deg, rgba(8, 14, 13, 0.88) 0%, rgba(8, 14, 13, 0.36) 40%, rgba(8, 14, 13, 0.0) 70%);
}
.vitrine-camada {
  position: relative;
  z-index: 2;
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: clamp(24px, 4vw, 56px) clamp(22px, 5vw, 92px);
}
.vitrine-topo { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.vitrine-topo .marca-logo { width: 184px; }
.vitrine-topo .marca-divisor { background: rgba(255, 255, 255, 0.38); }
.vitrine-topo .marca-modulo { color: #6EE7D8; }
.btn-tema-foto {
  background: rgba(11, 18, 17, 0.48);
  border: 1px solid rgba(255, 255, 255, 0.35);
  color: #FFFFFF;
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}
.btn-tema-foto:hover { background: rgba(11, 18, 17, 0.72); border-color: rgba(255, 255, 255, 0.65); color: #FFFFFF; }
.vitrine-rodape { display: flex; align-items: flex-end; justify-content: space-between; gap: 32px; flex-wrap: wrap; }
.vitrine-bloco { max-width: 580px; }
.vitrine-sub-topo { margin: 0 0 10px; font-size: 14px; font-weight: 600; color: #6EE7D8; letter-spacing: 0.02em; }
.capa-vitrine h1 { margin: 0; font-size: clamp(42px, 5.4vw, 76px); line-height: 1.02; letter-spacing: -0.028em; font-weight: 700; color: #FFFFFF; }
.vitrine-autor { margin: 14px 0 0; font-size: clamp(17px, 1.6vw, 22px); color: rgba(243, 247, 246, 0.9); font-weight: 500; }
.vitrine-resumo { margin: 18px 0 28px; font-size: 15px; color: rgba(243, 247, 246, 0.84); line-height: 1.5; }
.vitrine-resumo strong { color: #FFFFFF; font-variant-numeric: tabular-nums; }
.btn-foto-primario { background: #3BB8A8; color: #071412; border-color: transparent; }
.btn-foto-primario:hover { background: #5AD0C1; }
.btn-foto-sec {
  background: rgba(11, 18, 17, 0.54);
  color: #FFFFFF;
  border: 1px solid rgba(255, 255, 255, 0.42);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}
.btn-foto-sec:hover { background: rgba(11, 18, 17, 0.78); border-color: #FFFFFF; }
.capa-vitrine :focus-visible { outline: 3px solid #6EE7D8; outline-offset: 3px; }
.vitrine-credito { text-align: right; font-size: 13px; line-height: 1.5; color: rgba(243, 247, 246, 0.88); }
.vitrine-credito strong { display: block; color: #FFFFFF; font-weight: 600; }

/* ==================================================================
   m4 — CAPA DE COLECIONADOR (EXATA a m4_capa_colecionador.html)
   ================================================================== */
.capa-colecionador {
  min-height: 100vh;
  background: radial-gradient(circle at 50% 18%, var(--bg) 0%, var(--bg-studio) 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: clamp(12px, 1.8vw, 28px) clamp(16px, 4vw, 56px);
  gap: 10px;
}
.colec-barra-topo { width: 100%; max-width: 960px; display: flex; align-items: center; justify-content: flex-end; }
.livro {
  width: 100%;
  max-width: 960px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: inset 0 5px 0 0 var(--teal), var(--shadow-soft);
  padding: clamp(20px, 2.4vw, 34px) clamp(24px, 4vw, 54px);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: clamp(12px, 1.6vw, 20px);
}
.logo-vert-wrap { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 2px 10px; }
.logo-vert { width: 128px; height: auto; display: block; }
.logo-stamps { font-size: 13px; font-weight: 600; letter-spacing: 0.14em; text-transform: uppercase; color: var(--teal); }
.triptico { width: 100%; max-width: 780px; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; border-radius: var(--radius-md); overflow: hidden; }
.painel-ave { position: relative; aspect-ratio: 4 / 3; overflow: hidden; background: var(--surface-alt); border-radius: 10px; margin: 0; }
.painel-ave img { width: 100%; height: 100%; object-fit: cover; object-position: center 24%; }
.painel-ave figcaption {
  position: absolute;
  left: 8px;
  bottom: 8px;
  max-width: calc(100% - 16px);
  background: rgba(17, 24, 39, 0.76);
  color: #FFFFFF;
  font-size: 12px;
  line-height: 1.25;
  padding: 4px 10px;
  border-radius: 10px;
  text-align: left;
}
.painel-ave-comum { display: block; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.painel-ave-sci { display: block; font-style: italic; font-size: 11px; color: rgba(255, 255, 255, 0.85); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.colec-cabeca { max-width: 620px; }
.capa-colecionador h1 { margin: 0; font-size: clamp(34px, 4vw, 54px); line-height: 1.06; letter-spacing: -0.025em; font-weight: 700; }
.colec-subtitulo { margin: 8px 0 0; font-size: clamp(16px, 1.4vw, 19px); color: var(--text-sec); }
.linha-edicao {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px 18px;
  font-size: 13px;
  color: var(--text-muted);
  padding-top: 12px;
  border-top: 1px solid var(--border-subtle);
  width: 100%;
  max-width: 580px;
}
.linha-edicao strong { color: var(--text); font-variant-numeric: tabular-nums; }

/* ==================================================================
   m5 — GALERIA LIMPA (fiel a m5_galeria_limpa.html + botão Explorar)
   ================================================================== */
.capa-galeria { max-width: 1520px; width: 100%; margin: 0 auto; padding: clamp(18px, 2.4vw, 32px) clamp(18px, 4vw, 64px) 0; }
.faixa-capa {
  background: var(--surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-soft);
  padding: clamp(18px, 2.4vw, 28px) clamp(20px, 3vw, 40px);
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.faixa-capa .topo { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.galeria-miolo { display: flex; align-items: flex-end; justify-content: space-between; gap: 24px; flex-wrap: wrap; }
.capa-galeria h1 { margin: 0; font-size: clamp(30px, 3.4vw, 46px); line-height: 1.06; letter-spacing: -0.025em; font-weight: 700; }
.galeria-sub { margin: 8px 0 0; font-size: 15px; color: var(--text-sec); }
.progresso-compacto { margin-top: 12px; display: flex; align-items: center; gap: 14px; flex-wrap: wrap; font-size: 13px; color: var(--text-sec); }
.progresso-compacto strong { color: var(--text); font-variant-numeric: tabular-nums; }
.progresso-mini { width: 140px; }
.galeria-direita { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.galeria-mini-capa { margin: 0; width: 112px; background: var(--surface-alt); border: 1px solid var(--border-subtle); border-radius: 10px; padding: 4px; }
.galeria-mini-capa img { width: 100%; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 7px; }
.capitulos {
  display: flex;
  align-items: center;
  gap: 8px;
  overflow-x: auto;
  padding: 14px 2px 4px;
  border-top: 1px solid var(--border-subtle);
  scrollbar-width: none;
}
.capitulos::-webkit-scrollbar { display: none; }
.aba {
  border: 1px solid var(--border-ctrl);
  background: transparent;
  color: var(--text-sec);
  border-radius: 999px;
  padding: 8px 15px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
  transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}
.aba:hover { color: var(--text); border-color: var(--teal); }
.aba.ativa { background: var(--teal-soft); border-color: var(--teal); color: var(--teal); }

/* ==================================================================
   PÁGINA 2 — EXPLORAR ÁLBUM (P1 LIMPO + P2 MINIATURAS + MAPA BIOMAS)
   ================================================================== */
.explorar {
  flex: 1;
  width: 100%;
  max-width: 1360px;
  margin: 0 auto;
  padding: clamp(14px, 1.8vw, 22px) clamp(16px, 4vw, 48px) 28px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.exp-topo {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-subtle);
}
.exp-hero {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 14px;
  flex-wrap: wrap;
}
.exp-hero h1 {
  margin: 0;
  font-size: clamp(26px, 2.7vw, 36px);
  line-height: 1.08;
  letter-spacing: -0.025em;
  font-weight: 700;
}
.exp-sub { margin: 4px 0 0; font-size: 14px; color: var(--text-sec); }
.exp-sub strong { color: var(--text); font-variant-numeric: tabular-nums; }
.exp-hero-acoes { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

.modo-cards-toggle {
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--border-ctrl);
  border-radius: 999px;
  padding: 2px;
  background: var(--surface);
}
.modo-cards-btn {
  border: none;
  background: transparent;
  color: var(--text-sec);
  font-size: 12px;
  font-weight: 600;
  padding: 6px 11px;
  border-radius: 999px;
  cursor: pointer;
  white-space: nowrap;
}
.modo-cards-btn[aria-pressed="true"] {
  background: var(--teal-soft);
  color: var(--teal);
}

/* Autocomplete */
.busca-secao { position: relative; display: flex; flex-direction: column; gap: 10px; }
.combobox-wrap { position: relative; width: 100%; }
.busca-campo-box {
  position: relative;
  display: flex;
  align-items: center;
  background: var(--surface);
  border: 1.5px solid var(--border-ctrl);
  border-radius: 14px;
  box-shadow: var(--shadow-soft);
  transition: border-color 0.16s ease, box-shadow 0.16s ease;
}
.busca-campo-box:focus-within {
  border-color: var(--teal);
  outline: 3px solid var(--focus);
  outline-offset: 2px;
}
.busca-lupa { position: absolute; left: 16px; width: 20px; height: 20px; color: var(--teal); pointer-events: none; }
.busca-input {
  width: 100%;
  min-height: 52px;
  padding: 0 56px 0 48px;
  border: none;
  background: transparent;
  font-size: 16px;
  font-weight: 500;
  color: var(--text);
  border-radius: 14px;
  -webkit-appearance: none;
  appearance: none;
}
.busca-input::-webkit-search-cancel-button,
.busca-input::-webkit-search-decoration { display: none; }
.busca-input::placeholder { color: var(--text-muted); font-weight: 400; }
.busca-input:focus-visible { outline: none; }
.busca-atalho {
  position: absolute;
  right: 14px;
  padding: 3px 8px;
  border-radius: 7px;
  border: 1px solid var(--border);
  background: var(--surface-alt);
  color: var(--text-muted);
  font-size: 12px;
  font-weight: 600;
  pointer-events: none;
}
.busca-limpar {
  position: absolute;
  right: 6px;
  width: 44px;
  height: 44px;
  border-radius: 999px;
  border: none;
  background: transparent;
  color: var(--text-sec);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 15px;
}
.busca-limpar:hover { background: var(--surface-alt); color: var(--text); }
.busca-limpar[hidden], .busca-atalho[hidden] { display: none; }

.autocomplete-painel {
  position: absolute;
  top: calc(100% + 8px);
  left: 0;
  right: 0;
  z-index: 55;
  background: var(--surface);
  border: 1px solid var(--border-ctrl);
  border-radius: 16px;
  box-shadow: 0 24px 56px -18px rgba(17, 24, 39, 0.3), 0 4px 12px -4px rgba(17, 24, 39, 0.12);
  max-height: min(460px, 64vh);
  overflow-y: auto;
  padding: 8px;
}
.autocomplete-painel[hidden] { display: none; }
.ac-grupo + .ac-grupo { margin-top: 6px; padding-top: 6px; border-top: 1px solid var(--border-subtle); }
.ac-grupo-titulo { padding: 4px 12px 4px; font-size: 12px; font-weight: 700; letter-spacing: 0.03em; text-transform: uppercase; color: var(--text-muted); }
.ac-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 12px;
  border-radius: 10px;
  border: 1px solid transparent;
  background: transparent;
  cursor: pointer;
  text-align: left;
}
.ac-item:hover, .ac-item[aria-selected="true"] { background: var(--teal-soft); border-color: var(--teal); }
.ac-item-esq { display: flex; align-items: center; gap: 11px; min-width: 0; }
.ac-thumb { width: 40px; height: 30px; border-radius: 6px; object-fit: cover; flex-shrink: 0; background: var(--surface-alt); }
.ac-icone { width: 32px; height: 32px; border-radius: 8px; background: var(--surface-alt); color: var(--teal); display: grid; place-items: center; flex-shrink: 0; }
.ac-icone.especial { background: var(--special-bg); color: var(--special-text); }
.ac-icone svg { width: 16px; height: 16px; }
.ac-texto { min-width: 0; }
.ac-label { display: block; font-size: 14px; font-weight: 600; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ac-sub { display: block; font-size: 12px; color: var(--text-sec); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ac-label.italico, .ac-sub.italico { font-style: italic; }
.ac-item mark { background: var(--mark-bg); color: var(--mark-text); border-radius: 2px; padding: 0; font-weight: 700; }
.ac-count {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-sec);
  background: var(--surface-alt);
  padding: 3px 9px;
  border-radius: 999px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  flex-shrink: 0;
}
.ac-rodape { position: sticky; bottom: 0; background: var(--surface); padding-top: 6px; margin-top: 6px; border-top: 1px solid var(--border-subtle); }
.ac-ver-todos {
  width: 100%;
  min-height: 40px;
  border-radius: 10px;
  background: var(--surface-alt);
  color: var(--teal);
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
  padding: 9px 12px;
  text-align: left;
  border: 1px solid transparent;
}
.ac-ver-todos:hover, .ac-ver-todos[aria-selected="true"] { background: var(--teal-soft); border-color: var(--teal); }
.ac-vazio { padding: 16px; text-align: center; font-size: 14px; color: var(--text-sec); display: flex; flex-direction: column; align-items: center; gap: 10px; }
.ac-vazio-acoes { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }

/* Atalhos rápidos */
.atalhos-rapidos {
  display: flex;
  align-items: center;
  gap: 8px;
  overflow-x: auto;
  padding: 6px 4px;
  margin: -6px -4px;
  scrollbar-width: none;
}
.atalhos-rapidos::-webkit-scrollbar { display: none; }
.atalhos-label { font-size: 12px; font-weight: 600; color: var(--text-muted); white-space: nowrap; margin-right: 2px; }
.chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 38px;
  padding: 0 13px;
  border-radius: 999px;
  border: 1px solid var(--border-ctrl);
  background: var(--surface);
  color: var(--text);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
  transition: border-color 0.15s ease, background-color 0.15s ease, color 0.15s ease;
}
.chip:hover { border-color: var(--teal); background: var(--teal-soft); color: var(--teal); }
.chip.ativo { border-color: var(--teal); background: var(--teal-soft); color: var(--teal); }
.chip.especial { border-color: var(--special-border); background: var(--special-bg); color: var(--special-text); }
.chip-n { font-variant-numeric: tabular-nums; font-weight: 700; }

/* Grade de 6 Cards (P1 Limpo / P2 Fotos) */
.cards-grade { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.cat-card {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 10px;
  padding: 16px 18px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border);
  background: var(--surface);
  box-shadow: var(--shadow-card);
  text-align: left;
  cursor: pointer;
  color: inherit;
  min-height: 152px;
  transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
}
.cat-card:hover { transform: translateY(-2px); border-color: var(--teal); }
.cat-card.destaque { box-shadow: inset 0 3px 0 0 var(--special-border), var(--shadow-card); }
.cat-card.destaque:hover { border-color: var(--special-border); }
.cat-card-topo { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.cat-cabeca-inline { display: flex; align-items: center; gap: 12px; min-width: 0; }
.cat-icone-wrap { width: 38px; height: 38px; border-radius: 11px; background: var(--teal-soft); color: var(--teal); display: grid; place-items: center; flex-shrink: 0; }
.cat-card.destaque .cat-icone-wrap { background: var(--special-bg); color: var(--special-text); }
.cat-icone-wrap svg { width: 20px; height: 20px; }
.cat-card-corpo { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.cat-titulo { font-size: 17px; font-weight: 700; letter-spacing: -0.015em; color: var(--text); line-height: 1.2; }
.cat-dica { font-size: 13px; color: var(--text-sec); line-height: 1.3; }
.cat-seta { color: var(--text-muted); font-size: 18px; line-height: 1; flex-shrink: 0; }
.cat-thumbs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }
.cat-thumb { height: 66px; border-radius: 8px; overflow: hidden; background: var(--surface-alt); }
.cat-thumb img { width: 100%; height: 100%; object-fit: cover; object-position: center 26%; }
.cat-card-rodape { display: flex; flex-direction: column; gap: 2px; padding-top: 9px; border-top: 1px solid var(--border-subtle); }
.cat-metrica { font-size: 14px; font-weight: 700; color: var(--teal); font-variant-numeric: tabular-nums; }
.cat-card.destaque .cat-metrica { color: var(--special-text); }
.cat-subtitulo { font-size: 12px; color: var(--text-sec); line-height: 1.35; }

/* Breadcrumb & Drill-down */
.breadcrumb { display: flex; align-items: center; flex-wrap: wrap; gap: 4px 6px; font-size: 13px; color: var(--text-muted); margin-bottom: 6px; }
.breadcrumb[hidden] { display: none; }
.breadcrumb button { background: transparent; border: none; padding: 6px 8px; border-radius: 6px; cursor: pointer; color: var(--teal); font-weight: 600; font-size: 13px; min-height: 32px; }
.breadcrumb button:hover { background: var(--teal-soft); }
.breadcrumb .bc-atual { color: var(--text); font-weight: 600; padding: 6px 2px; }
.breadcrumb .bc-sep { color: var(--border-ctrl); }

.painel-drill { display: flex; flex-direction: column; gap: 16px; }
.drill-cabeca { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
.drill-cabeca h1 { margin: 0; font-size: clamp(22px, 2.5vw, 32px); letter-spacing: -0.02em; }
.drill-desc { margin: 4px 0 0; font-size: 14px; color: var(--text-sec); max-width: 720px; }
.drill-abas { display: flex; align-items: center; gap: 8px; overflow-x: auto; padding: 6px 4px; margin: -6px -4px; }
.drill-filtro-inline { max-width: 340px; }
.drill-filtro-inline input { width: 100%; min-height: 40px; padding: 0 14px; border-radius: 999px; border: 1px solid var(--border-ctrl); background: var(--surface); font-size: 14px; color: var(--text); }
.drill-secao-titulo { margin: 8px 0 4px; font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.03em; color: var(--text-muted); }
.drill-grade { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.drill-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px;
  border-radius: 14px;
  border: 1px solid var(--border);
  background: var(--surface);
  box-shadow: var(--shadow-card);
  text-align: left;
  cursor: pointer;
  color: inherit;
  transition: border-color 0.14s ease, transform 0.14s ease;
}
.drill-item:hover { border-color: var(--teal); transform: translateY(-1px); }
.drill-item.especial { box-shadow: inset 0 3px 0 0 var(--special-border), var(--shadow-card); }
.drill-item-esq { display: flex; align-items: center; gap: 12px; min-width: 0; }
.drill-thumb { width: 48px; height: 36px; border-radius: 8px; object-fit: cover; flex-shrink: 0; background: var(--surface-alt); }
.drill-item-titulo { display: block; font-size: 15px; font-weight: 700; color: var(--text); line-height: 1.25; }
.drill-item-titulo.italico { font-style: italic; }
.drill-item-sub { display: block; margin-top: 2px; font-size: 12px; color: var(--text-sec); line-height: 1.3; }
.drill-count {
  font-size: 13px;
  font-weight: 700;
  color: var(--teal);
  background: var(--teal-soft);
  padding: 4px 10px;
  border-radius: 999px;
  font-variant-numeric: tabular-nums;
  flex-shrink: 0;
}
.drill-item.especial .drill-count { background: var(--special-bg); color: var(--special-text); }

/* Mapa vetorial do Brasil */
.mapa-layout { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(260px, 0.9fr); gap: 18px; align-items: start; }
.mapa-cartao {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 16px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.mapa-svg-wrap { width: 100%; max-width: 520px; margin: 0 auto; }
.mapa-svg { width: 100%; height: auto; display: block; }
.bioma-path { fill: var(--bioma-base); stroke: var(--bioma-stroke); stroke-width: 1.6; cursor: pointer; transition: fill 0.15s ease; }
.bioma-path.com-registro { fill: var(--bioma-ativo); }
.bioma-path:hover, .bioma-path:focus-visible { fill: var(--bioma-hover); outline: none; stroke: var(--teal); stroke-width: 2.2; }
.bioma-label { font-family: var(--font); font-size: 11px; font-weight: 700; fill: var(--text); text-anchor: middle; pointer-events: none; opacity: 0.78; }
.mapa-pino-exato { fill: var(--teal); stroke: #FFFFFF; stroke-width: 2; cursor: pointer; }
.mapa-pino-exato:hover, .mapa-pino-exato:focus-visible { fill: var(--teal-hover); outline: none; stroke: var(--focus-on-primary); stroke-width: 2.5; }
.mapa-circulo-aprox { fill: rgba(217, 119, 6, 0.25); stroke: var(--special-border); stroke-width: 2; stroke-dasharray: 4 3; cursor: pointer; }
.mapa-circulo-aprox:hover, .mapa-circulo-aprox:focus-visible { fill: rgba(217, 119, 6, 0.42); outline: none; }
.mapa-legenda { display: flex; flex-wrap: wrap; gap: 10px 16px; font-size: 12px; color: var(--text-sec); border-top: 1px solid var(--border-subtle); padding-top: 10px; }
.legenda-item { display: inline-flex; align-items: center; gap: 6px; }
.leg-dot { width: 11px; height: 11px; border-radius: 999px; background: var(--teal); border: 1.5px solid #FFFFFF; display: inline-block; }
.leg-ring { width: 13px; height: 13px; border-radius: 999px; background: rgba(217, 119, 6, 0.25); border: 1.5px dashed var(--special-border); display: inline-block; }
.mapa-lado { display: flex; flex-direction: column; gap: 12px; }
.mapa-previa {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 14px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.mapa-previa-foto { width: 100%; aspect-ratio: 16 / 10; border-radius: 10px; object-fit: cover; background: var(--surface-alt); }
.mapa-previa h3 { margin: 0; font-size: 16px; }
.mapa-previa p { margin: 0; font-size: 13px; color: var(--text-sec); line-height: 1.4; }
.mapa-lista-pontos { display: flex; flex-direction: column; gap: 8px; max-height: 360px; overflow-y: auto; }
.mapa-ponto-btn {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--surface);
  cursor: pointer;
  text-align: left;
}
.mapa-ponto-btn:hover, .mapa-ponto-btn.ativo { border-color: var(--teal); background: var(--teal-soft); }
.mapa-ponto-btn.protegido { border-color: var(--special-border); }

/* ==================================================================
   CATÁLOGO / GRADE DE FIGURINHAS
   ================================================================== */
.catalogo { flex: 1; width: 100%; max-width: 1520px; margin: 0 auto; padding: clamp(20px, 2.6vw, 32px) clamp(18px, 4vw, 64px) 48px; }
.album-barra-topo { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding-bottom: 18px; margin-bottom: 16px; border-bottom: 1px solid var(--border-subtle); }
.album-acoes-barra { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.catalogo-topo { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 16px; }
.catalogo-titulo-wrap { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.catalogo-titulo { margin: 0; font-size: clamp(22px, 2.2vw, 28px); font-weight: 700; letter-spacing: -0.015em; }
.catalogo-acoes { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.contador { font-size: 13px; font-weight: 600; background: var(--teal-soft); color: var(--teal); padding: 5px 12px; border-radius: 999px; }
.filtro-ativo-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 2px 4px 2px 12px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--teal);
  color: var(--teal);
  font-size: 13px;
  font-weight: 600;
}
.filtro-ativo-chip[hidden] { display: none; }
.filtro-ativo-chip button {
  width: 30px;
  height: 30px;
  border-radius: 999px;
  border: none;
  background: var(--teal-soft);
  color: var(--teal);
  cursor: pointer;
  font-weight: 700;
  display: inline-grid;
  place-items: center;
}
.barra-filtros { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 20px; padding-bottom: 14px; border-bottom: 1px solid var(--border-subtle); }
.barra-filtros .capitulos { padding-top: 0; border-top: none; }
.busca-wrap { flex: 0 1 260px; min-width: 190px; }
.busca-wrap input { width: 100%; min-height: 40px; padding: 0 14px; border-radius: 999px; border: 1px solid var(--border-ctrl); background: var(--surface); font-size: 14px; color: var(--text); }

.grade { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 18px; }
:root[data-capa="galeria"] .grade { grid-template-columns: repeat(5, minmax(0, 1fr)); }

.figurinha {
  background: var(--surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  overflow: hidden;
  padding: 8px 8px 12px;
  text-align: left;
  color: inherit;
  display: flex;
  flex-direction: column;
  gap: 10px;
  box-shadow: var(--shadow-card);
  transition: transform 0.18s ease, border-color 0.18s ease;
}
button.figurinha { cursor: pointer; }
.figurinha:hover { transform: translateY(-2px); border-color: var(--teal); }
.figurinha.especial { border-color: var(--special-border); }
.foto-wrap { position: relative; aspect-ratio: 4 / 3; border-radius: 10px; overflow: hidden; background: var(--surface-alt); }
.foto-wrap img { width: 100%; height: 100%; object-fit: cover; object-position: center 25%; }
.badges-card { position: absolute; inset: 8px 8px auto 8px; display: flex; justify-content: space-between; align-items: flex-start; gap: 6px; }
.badges-dir { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 4px; }
.legenda { padding: 0 4px; }
.legenda .comum { margin: 0; font-size: 14px; font-weight: 700; color: var(--text); line-height: 1.25; }
.legenda .cientifico { margin: 2px 0 0; font-size: 12px; font-style: italic; color: var(--text-sec); }
.legenda .meta { margin: 6px 0 0; font-size: 12px; color: var(--text-muted); }

.carregar-mais-wrap { display: flex; justify-content: center; margin-top: 24px; }
.carregar-mais-wrap[hidden] { display: none; }

.cartao-vazio {
  border: 2px dashed var(--border);
  border-radius: var(--radius-md);
  padding: 18px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 8px;
  color: var(--text-muted);
  min-height: 200px;
}

.vazio {
  max-width: 560px;
  margin: 40px auto;
  padding: 32px 28px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}
.vazio[hidden] { display: none; }
.vazio h2 { margin: 8px 0 4px; color: var(--teal); }
.vazio p { margin: 0; color: var(--text-sec); line-height: 1.55; }
.sem-resultados { text-align: center; color: var(--text-sec); padding: 32px 16px; }

/* Popover de escolha de capa */
.menu-capa {
  position: fixed;
  z-index: 60;
  width: min(310px, calc(100vw - 24px));
  background: var(--surface);
  border: 1px solid var(--border-ctrl);
  border-radius: 14px;
  box-shadow: 0 20px 50px -18px rgba(0, 0, 0, 0.35), 0 4px 12px -4px rgba(0, 0, 0, 0.14);
  padding: 6px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.menu-capa[hidden] { display: none; }
.menu-capa-titulo { padding: 8px 12px 6px; font-size: 12px; font-weight: 700; letter-spacing: 0.03em; text-transform: uppercase; color: var(--text-muted); }
.menu-capa-item {
  width: 100%;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 10px;
  padding: 9px 12px;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  text-align: left;
  cursor: pointer;
  color: var(--text);
}
.menu-capa-item:hover { background: var(--surface-alt); }
.menu-capa-item[aria-checked="true"] { background: var(--teal-soft); border-color: var(--teal); }
.menu-capa-item strong { display: block; font-size: 14px; font-weight: 600; }
.menu-capa-item small { display: block; font-size: 12px; color: var(--text-sec); margin-top: 2px; line-height: 1.3; }
.menu-capa-check { color: var(--teal); font-weight: 700; font-size: 15px; flex-shrink: 0; margin-top: 1px; }
.menu-capa-sep { height: 1px; background: var(--border-subtle); margin: 4px 8px; }
.menu-capa-reset { width: 100%; background: transparent; border: none; border-radius: 10px; padding: 9px 12px; font-size: 13px; font-weight: 600; color: var(--teal); text-align: left; cursor: pointer; }
.menu-capa-reset:hover { background: var(--surface-alt); }

/* Modal HD e Apresentação TV */
.modal { position: fixed; inset: 0; z-index: 70; display: grid; place-items: center; padding: max(16px, 3vw); }
.modal[hidden] { display: none; }
.modal-fundo { position: absolute; inset: 0; background: rgba(0, 0, 0, 0.78); }
.modal-cartao {
  position: relative;
  z-index: 1;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 18px;
  max-width: 1120px;
  width: 100%;
  max-height: 92vh;
  overflow: auto;
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(260px, 1fr);
  box-shadow: 0 28px 70px -20px rgba(0, 0, 0, 0.65);
}
.modal-imagem-wrap { background: #0A1110; display: grid; place-items: center; min-height: 280px; }
.modal-imagem-wrap img { max-width: 100%; max-height: 82vh; object-fit: contain; }
.modal-info { padding: 24px; display: flex; flex-direction: column; gap: 10px; }
.modal-info h2 { margin: 0; font-size: 22px; line-height: 1.2; }
.modal-info .cientifico { color: var(--text-sec); margin: 0; }
.modal-selos { display: flex; flex-wrap: wrap; gap: 6px; }
.modal-selos[hidden] { display: none; }
.detalhes, .nota { margin: 0; font-size: 14px; line-height: 1.5; color: var(--text-sec); }
.detalhes[hidden], .nota[hidden] { display: none; }
.numero { font-size: 13px; font-weight: 700; color: var(--teal); font-variant-numeric: tabular-nums; }
.modal-mapa-link { align-self: flex-start; color: var(--teal); font-size: 13px; font-weight: 600; text-decoration: none; padding: 6px 10px; border-radius: 8px; border: 1px solid var(--border-ctrl); background: var(--surface-alt); }
.modal-mapa-link:hover { border-color: var(--teal); background: var(--teal-soft); }
.modal-mapa-link[hidden] { display: none; }
.modal-nav { margin-top: auto; display: flex; gap: 8px; padding-top: 14px; }
.btn-fechar { position: absolute; top: 12px; right: 12px; z-index: 2; width: 40px; height: 40px; border-radius: 999px; border: 1px solid var(--border-ctrl); background: var(--surface); color: var(--text); cursor: pointer; display: grid; place-items: center; font-size: 16px; }

.apresentacao {
  position: fixed;
  inset: 0;
  z-index: 90;
  background: #070E0D;
  color: #F4F7F6;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 18px;
  padding: clamp(20px, 5vh, 56px) clamp(20px, 5vw, 96px);
}
.apresentacao[hidden] { display: none; }
.apres-topo { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.apres-topo .marca-divisor { background: rgba(255, 255, 255, 0.35); }
.apres-topo .marca-modulo { color: #6EE7D8; }
.apres-controles-topo { display: flex; align-items: center; gap: 12px; }
.apres-contador { font-size: 16px; font-weight: 600; font-variant-numeric: tabular-nums; color: rgba(244, 247, 246, 0.85); }
.apres-palco { flex: 1; min-height: 0; display: grid; place-items: center; }
.apres-palco img { max-width: 100%; max-height: 100%; object-fit: contain; border-radius: 12px; }
.apres-rodape { display: flex; align-items: center; justify-content: space-between; gap: 18px; flex-wrap: wrap; }
.apres-legenda { display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; font-size: 17px; }
.apres-legenda strong { font-size: clamp(18px, 1.8vw, 24px); }
.apres-local { color: rgba(244, 247, 246, 0.78); font-size: 15px; }
.apres-nav { display: flex; align-items: center; gap: 10px; }
.apres-btn { min-height: 44px; padding: 0 16px; font-size: 14px; background: rgba(255, 255, 255, 0.10); color: #FFFFFF; border: 1px solid rgba(255, 255, 255, 0.30); }
.apres-btn:hover { background: rgba(255, 255, 255, 0.22); }
.apres-btn-primario { min-height: 44px; padding: 0 20px; font-size: 14px; background: #3BB8A8; color: #071412; border: 1px solid transparent; }
.apres-btn-primario:hover { background: #5AD0C1; }

.rodape {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 16px clamp(18px, 4vw, 64px);
  font-size: 13px;
  color: var(--text-muted);
  border-top: 1px solid var(--border-subtle);
}

/* ==================================================================
   PÁGINA TAXONOMIA (Ordens → Famílias com ícones e carimbo) & FAMÍLIA
   ================================================================== */
.taxonomia-raiz,
.familia-raiz {
  max-width: 1180px;
  margin: 0 auto;
  padding: 20px clamp(16px, 3vw, 28px) 48px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.tax-cabeca {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.tax-cabeca h1 {
  margin: 0;
  font-size: clamp(26px, 3vw, 34px);
  letter-spacing: -0.025em;
  line-height: 1.1;
}
.tax-sub {
  margin: 6px 0 0;
  font-size: 14px;
  color: var(--text-sec);
}
.tax-sub strong { color: var(--text); }

.tax-progresso-wrap {
  min-width: 240px;
  max-width: 340px;
  flex: 1 1 240px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.tax-progresso-topo {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  font-size: 13px;
  color: var(--text-sec);
}
.tax-progresso-topo strong {
  color: var(--teal-text);
  font-variant-numeric: tabular-nums;
}

.tax-controles {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.tax-barra-filtros {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.tax-filtros-esq {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.tax-switch {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-height: 40px;
  padding: 0 14px 0 8px;
  border-radius: 999px;
  border: 1px solid var(--border-ctrl);
  background: var(--surface);
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  cursor: pointer;
  user-select: none;
  transition: border-color 140ms ease, background-color 140ms ease;
}
.tax-switch:hover { border-color: var(--teal); }
.tax-switch input {
  position: absolute;
  opacity: 0;
  width: 1px;
  height: 1px;
  pointer-events: none;
}
.tax-switch-trilho {
  position: relative;
  width: 36px;
  height: 20px;
  border-radius: 999px;
  background: var(--border-ctrl);
  transition: background-color 160ms ease;
  flex-shrink: 0;
}
.tax-switch-trilho::after {
  content: "";
  position: absolute;
  top: 2px;
  left: 2px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #FFFFFF;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.22);
  transition: transform 160ms ease;
}
.tax-switch input:checked + .tax-switch-trilho {
  background: var(--teal);
}
.tax-switch input:checked + .tax-switch-trilho::after {
  transform: translateX(16px);
}
.tax-switch input:focus-visible + .tax-switch-trilho {
  outline: 3px solid var(--focus);
  outline-offset: 2px;
}

.tax-status-chips {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.tax-contador-linha {
  font-size: 13px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.tax-aviso-fora {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 12px 16px;
  border-radius: 12px;
  background: var(--teal-soft);
  border: 1px solid var(--teal);
  font-size: 13px;
  color: var(--text);
}
.tax-aviso-fora[hidden] { display: none; }

.ordens-lista {
  display: flex;
  flex-direction: column;
  gap: 28px;
  margin-top: 4px;
}
.ordem-bloco {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.ordem-cabeca {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-subtle);
}
.ordem-titulo-wrap {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}
.ordem-titulo-wrap h2 {
  margin: 0;
  font-size: clamp(18px, 1.8vw, 21px);
  letter-spacing: -0.015em;
  color: var(--text);
}
.ordem-pt {
  font-size: 13px;
  color: var(--text-sec);
  font-weight: 500;
}
.ordem-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}
.ordem-meta strong { color: var(--teal-text); }
.ordem-chip-extra {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 0 10px;
  border-radius: 999px;
  border: 1px solid var(--border-ctrl);
  background: var(--surface);
  font-size: 12px;
  font-weight: 600;
  color: var(--teal-text);
  cursor: pointer;
}
.ordem-chip-extra:hover { border-color: var(--teal); background: var(--teal-soft); }

.familias-grade {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(168px, 1fr));
  gap: 14px;
}
.familia-card {
  position: relative;
  display: flex;
  flex-direction: column;
  text-align: left;
  padding: 10px 10px 12px;
  border-radius: 14px;
  border: 1px solid var(--border-subtle);
  background: var(--surface);
  box-shadow: var(--shadow-card);
  cursor: pointer;
  transition: transform 150ms ease, border-color 150ms ease, box-shadow 150ms ease;
}
.familia-card:hover {
  transform: translateY(-2px);
  border-color: var(--teal);
  box-shadow: var(--shadow-hover);
}
.familia-card.colecionada {
  box-shadow: inset 0 3px 0 0 var(--teal), var(--shadow-card);
}
.familia-card.colecionada.premiada {
  box-shadow: inset 0 3px 0 0 var(--special-border), var(--shadow-card);
}
.familia-card.colecionada.premiada:hover {
  border-color: var(--special-border);
}

.familia-icone-palco {
  position: relative;
  height: 118px;
  border-radius: 10px;
  background: var(--surface-alt);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 10px;
  overflow: hidden;
}
.familia-icone-img {
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  object-fit: contain;
  transition: transform 180ms ease, opacity 180ms ease, filter 180ms ease;
}
.familia-card:not(.colecionada) .familia-icone-img {
  filter: brightness(0);
  opacity: 0.20;
}
.familia-card:not(.colecionada):hover .familia-icone-img,
.familia-card:not(.colecionada):focus-visible .familia-icone-img {
  opacity: 0.36;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"]) .familia-card:not(.colecionada) .familia-icone-img {
    filter: brightness(0) invert(1);
    opacity: 0.24;
  }
  :root:not([data-tema="claro"]) .familia-card:not(.colecionada):hover .familia-icone-img,
  :root:not([data-tema="claro"]) .familia-card:not(.colecionada):focus-visible .familia-icone-img {
    opacity: 0.40;
  }
}
:root[data-tema="escuro"] .familia-card:not(.colecionada) .familia-icone-img {
  filter: brightness(0) invert(1);
  opacity: 0.24;
}
:root[data-tema="escuro"] .familia-card:not(.colecionada):hover .familia-icone-img,
:root[data-tema="escuro"] .familia-card:not(.colecionada):focus-visible .familia-icone-img {
  opacity: 0.40;
}
.familia-card.colecionada .familia-icone-img {
  filter: none;
  opacity: 1;
}
.familia-card.colecionada:hover .familia-icone-img {
  transform: scale(1.04);
}

/* Carimbo de borracha inclinado sobre o ícone da família */
.familia-carimbo {
  position: absolute;
  top: 7px;
  right: 7px;
  min-width: 52px;
  min-height: 52px;
  padding: 5px 6px;
  border-radius: 999px;
  border: 2px solid var(--teal);
  outline: 1.5px dashed var(--teal);
  outline-offset: -4px;
  background: var(--surface);
  color: var(--teal-text);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  line-height: 1;
  transform: rotate(-9deg);
  box-shadow: 0 2px 6px rgba(17, 24, 39, 0.14);
  pointer-events: none;
}
.familia-card.premiada .familia-carimbo,
.familia-hero-palco.premiada .familia-carimbo {
  border-color: var(--special-border);
  outline-color: var(--special-border);
  background: var(--special-bg);
  color: var(--special-text);
}
.carimbo-num {
  font-size: 15px;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}
.carimbo-rot {
  margin-top: 2px;
  font-size: 9px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.familia-corpo {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 10px 2px 0;
  flex: 1 1 auto;
}
.familia-nome {
  font-size: 15px;
  font-weight: 700;
  color: var(--text);
  line-height: 1.2;
}
.familia-pt {
  font-size: 12px;
  color: var(--text-sec);
  line-height: 1.3;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.familia-meta {
  margin-top: auto;
  padding-top: 7px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}
.familia-card.colecionada .familia-meta {
  color: var(--teal-text);
}
.familia-card.colecionada.premiada .familia-meta {
  color: var(--special-text);
}
.familia-barra {
  margin-top: 5px;
  height: 4px;
  border-radius: 999px;
  background: var(--surface-alt);
  overflow: hidden;
}
.familia-barra > span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--teal);
}
.familia-card.premiada .familia-barra > span {
  background: var(--special-border);
}

.tax-credito {
  margin: 8px 0 0;
  padding-top: 14px;
  border-top: 1px solid var(--border-subtle);
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.5;
}
.tax-credito a {
  color: var(--teal-text);
  text-decoration: none;
}
.tax-credito a:hover { text-decoration: underline; }

.tax-vazio {
  padding: 28px 20px;
  border-radius: 16px;
  border: 1px dashed var(--border-ctrl);
  background: var(--surface);
  text-align: center;
  color: var(--text-sec);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

/* Página dedicada da família */
.familia-hero {
  display: flex;
  align-items: center;
  gap: 24px;
  flex-wrap: wrap;
  padding: 22px;
  border-radius: 18px;
  border: 1px solid var(--border-subtle);
  background: var(--surface);
  box-shadow: var(--shadow-card);
}
.familia-hero.colecionada {
  box-shadow: inset 0 3px 0 0 var(--teal), var(--shadow-card);
}
.familia-hero.premiada {
  box-shadow: inset 0 3px 0 0 var(--special-border), var(--shadow-card);
}
.familia-hero-palco {
  position: relative;
  width: 156px;
  height: 144px;
  flex-shrink: 0;
  border-radius: 14px;
  background: var(--surface-alt);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 12px;
}
.familia-hero-palco img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}
.familia-hero-palco.sem-registro img {
  filter: brightness(0);
  opacity: 0.22;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"]) .familia-hero-palco.sem-registro img {
    filter: brightness(0) invert(1);
    opacity: 0.28;
  }
}
:root[data-tema="escuro"] .familia-hero-palco.sem-registro img {
  filter: brightness(0) invert(1);
  opacity: 0.28;
}
.familia-hero-texto {
  flex: 1 1 280px;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.familia-kicker {
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--teal-text);
}
.familia-hero-texto h1 {
  margin: 0;
  font-size: clamp(26px, 3vw, 36px);
  letter-spacing: -0.025em;
  line-height: 1.08;
}
.familia-hero-pt {
  margin: 0;
  font-size: 16px;
  color: var(--text-sec);
  font-weight: 500;
}
.familia-hero-metricas {
  margin: 6px 0 0;
  font-size: 14px;
  color: var(--text-sec);
  font-variant-numeric: tabular-nums;
}
.familia-hero-metricas strong { color: var(--text); }
.familia-hero-acoes {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 8px;
}
.familia-filtros {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.familia-vazia {
  padding: 28px 24px;
  border-radius: 16px;
  border: 1px dashed var(--border-ctrl);
  background: var(--surface);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.familia-vazia h2 {
  margin: 0;
  font-size: 18px;
}
.familia-vazia p {
  margin: 0;
  font-size: 14px;
  color: var(--text-sec);
  line-height: 1.5;
  max-width: 720px;
}
.familia-exemplos {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 4px;
}
.familia-exemplo-pill {
  padding: 5px 12px;
  border-radius: 999px;
  background: var(--surface-alt);
  border: 1px solid var(--border-subtle);
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
}

/* ==================================================================
   RESPONSIVIDADE — Smart TV (>= 1700px) — overscan 5% (54px/96px)
   ================================================================== */
@media (min-width: 1700px) {
  .marca-logo, .caderno-topo .marca-logo { width: 224px; }
  .vitrine-topo .marca-logo { width: 230px; }
  .marca-modulo { font-size: 18px; }
  .btn { min-height: 54px; padding: 0 26px; font-size: 18px; }
  .btn-fantasma, .btn-compacto { min-height: 48px; padding: 0 20px; font-size: 18px; }
  .caderno-pagina { padding: 54px 96px; }
  .caderno-desc, .caderno-metricas { font-size: 19px; }
  .caderno-legenda-texto { font-size: 16px; }
  .capa-mosaico { max-width: 1920px; padding: 54px 96px; }
  .mosaico-grade { max-width: 780px; gap: 22px; }
  .progresso-linha { height: 10px; }
  .progresso-topo { font-size: 18px; }
  .progresso-extra, .mosaico-rodape, .caderno-rodape { font-size: 16px; }
  .fig-m2-nome { font-size: 18px; }
  .fig-m2-sci { font-size: 15px; }
  .selo-num, .selo-especial, .selo-capa, .selo-gps { font-size: 14px; padding: 4px 12px; }
  .vazia-num { font-size: 18px; }
  .vazia-texto { font-size: 15px; }
  .vitrine-camada { padding: 54px 96px 72px; }
  .vitrine-sub-topo { font-size: 18px; }
  .vitrine-resumo { font-size: 20px; }
  .vitrine-credito { font-size: 17px; }
  .colec-barra-topo, .livro { max-width: 1280px; }
  .livro { padding: 52px 72px; gap: 28px; }
  .logo-vert { width: 168px; }
  .logo-stamps { font-size: 16px; }
  .linha-edicao { font-size: 16px; max-width: 720px; }
  .painel-ave figcaption { font-size: 14px; }
  .capa-galeria { max-width: 1920px; padding: 54px 96px 0; }
  .catalogo { max-width: 1920px; padding: 36px 96px 54px; }
  .explorar, .taxonomia-raiz, .familia-raiz { max-width: 1920px; padding: 54px 96px 54px; gap: 20px; }
  .exp-hero h1, .tax-cabeca h1 { font-size: 46px; }
  .exp-sub, .tax-sub, .ordem-pt, .ordem-meta, .tax-contador-linha, .tax-credito { font-size: 18px; }
  .tax-switch { min-height: 48px; font-size: 18px; }
  .ordem-titulo-wrap h2 { font-size: 26px; }
  .familias-grade { grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 20px; }
  .familia-icone-palco { height: 148px; }
  .familia-nome { font-size: 19px; }
  .familia-pt, .familia-meta { font-size: 15px; }
  .familia-carimbo { min-width: 60px; min-height: 60px; }
  .carimbo-num { font-size: 18px; }
  .carimbo-rot { font-size: 10px; }
  .busca-input { min-height: 64px; font-size: 20px; padding-left: 60px; }
  .busca-lupa { left: 20px; width: 24px; height: 24px; }
  .busca-atalho { display: none !important; }
  .atalhos-label { font-size: 18px; }
  .atalhos-rapidos, .drill-abas { padding: 10px 8px; margin: -10px -8px; }
  .chip, .aba { min-height: 48px; padding: 0 20px; font-size: 18px; }
  .cards-grade { gap: 20px; }
  .cat-card { padding: 20px 24px; min-height: 190px; }
  .cat-icone-wrap { width: 48px; height: 48px; }
  .cat-icone-wrap svg { width: 24px; height: 24px; }
  .cat-titulo { font-size: 24px; }
  .cat-dica, .cat-subtitulo { font-size: 18px; }
  .cat-metrica { font-size: 20px; }
  .cat-thumb { height: 84px; }
  .rodape { font-size: 18px; padding: 18px 96px 40px; }
  .legenda .comum { font-size: 18px; }
  .legenda .cientifico, .legenda .meta { font-size: 15px; }
  .grade { gap: 24px; }
  button:focus-visible, a:focus-visible, input:focus-visible, [tabindex]:focus-visible { outline-width: 4px; outline-offset: 4px; }
}

/* ==================================================================
   RESPONSIVIDADE — Tablet e Mobile
   ================================================================== */
@media (max-width: 1180px) {
  .grade, :root[data-capa="galeria"] .grade { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}

@media (max-width: 980px) {
  .cards-grade, .drill-grade { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .mapa-layout { grid-template-columns: 1fr; }
}

@media (max-width: 900px) {
  .caderno-pagina { padding: 18px 18px 24px; gap: 18px; }
  .caderno-miolo, .mosaico-hero { grid-template-columns: 1fr; gap: 22px; }
  .caderno-desc { margin-top: 12px; font-size: 14px; line-height: 1.5; }
  .caderno-metricas { margin: 16px 0 18px; padding: 12px 0; font-size: 14px; gap: 6px 12px; }
  .caderno-moldura { padding: 10px 10px 12px; }
  .capa-mosaico { padding: 18px 16px 24px; gap: 20px; }
  .mosaico-grade { max-width: 100%; justify-self: stretch; }
  .progresso-bloco { margin: 18px 0 20px; }
  .acoes .btn { flex: 1 1 auto; }
  .fig-m2 { padding: 6px 6px 10px; }
  .fig-m2-nome { font-size: 13px; }
  .fig-vazia { min-height: 150px; padding: 12px; }
}

@media (max-width: 780px) {
  .modal-cartao { grid-template-columns: 1fr; }
  .vitrine-camada { padding: 20px 18px 28px; }
  .vitrine-fundo { object-position: 64% 24%; }
  .vitrine-scrim {
    background: linear-gradient(180deg, rgba(8, 14, 13, 0.62) 0%, rgba(8, 14, 13, 0.08) 28%, rgba(8, 14, 13, 0.16) 48%, rgba(8, 14, 13, 0.90) 80%, rgba(8, 14, 13, 0.96) 100%);
  }
  .vitrine-rodape { align-items: flex-start; gap: 18px; }
  .vitrine-resumo { margin: 14px 0 20px; font-size: 14px; }
  .vitrine-credito { text-align: left; }
}

@media (max-width: 680px) {
  .marca-wrap { gap: 10px; }
  .marca-logo, .caderno-topo .marca-logo, .vitrine-topo .marca-logo { width: 160px; }
  .marca-divisor { height: 18px; }
  .marca-modulo { font-size: 13px; }
  .capa-galeria { padding: 14px 14px 0; }
  .faixa-capa { padding: 16px 14px 14px; gap: 14px; }
  .galeria-miolo { align-items: stretch; gap: 14px; }
  .galeria-mini-capa { display: none; }
  .catalogo { padding: 16px 14px 32px; }
  .explorar, .taxonomia-raiz, .familia-raiz { padding: 12px 12px 28px; gap: 14px; }
  .cards-grade, .drill-grade { grid-template-columns: 1fr; gap: 10px; }
  .familias-grade { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .familia-icone-palco { height: 100px; padding: 8px; }
  .familia-carimbo { min-width: 44px; min-height: 44px; padding: 4px; top: 5px; right: 5px; }
  .carimbo-num { font-size: 13px; }
  .carimbo-rot { font-size: 8px; }
  .familia-hero { padding: 16px; gap: 16px; }
  .familia-hero-palco { width: 112px; height: 104px; padding: 8px; }
  .tax-progresso-wrap { min-width: 0; width: 100%; max-width: none; }
  .cat-card { min-height: auto; padding: 15px 16px; }
  .busca-input { font-size: 16px; padding: 0 50px 0 44px; }
  .busca-atalho { display: none !important; }
  .atalhos-label { display: none; }
  .atalhos-rapidos { mask-image: linear-gradient(to right, #000 88%, transparent); -webkit-mask-image: linear-gradient(to right, #000 88%, transparent); padding-right: 28px; }
  .chip, .aba, .breadcrumb button { min-height: 44px; display: inline-flex; align-items: center; }
  .filtro-ativo-chip button { width: 38px; height: 38px; }
  .grade, :root[data-capa="galeria"] .grade { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
  .figurinha { padding: 6px 6px 10px; }
  .legenda .comum { font-size: 13px; }
  .cartao-vazio { min-height: 150px; }
  .capa-colecionador { padding: 14px 12px 24px; justify-content: flex-start; }
  .livro { padding: 24px 16px 22px; gap: 16px; }
  .logo-vert { width: 124px; }
  .triptico { gap: 6px; }
  .painel-ave { aspect-ratio: 3 / 4; }
  .painel-ave figcaption { left: 4px; right: 4px; bottom: 4px; padding: 3px 6px; max-width: none; font-size: 10px; }
  .painel-ave-sci { display: none; }
  .album-barra-topo { flex-wrap: wrap; }
}

@media (max-width: 520px) {
  .marca-logo, .caderno-topo .marca-logo, .vitrine-topo .marca-logo { width: 160px; }
  .btn-tema-texto { display: none; }
  .topo-controles { gap: 5px; }
  .btn-capa-topo { min-height: 40px; padding: 0 9px; gap: 4px; font-size: 12px; }
  .btn-tema-topo { width: 40px; min-height: 40px; padding: 0; }
  .exp-topo .btn-capa-topo, .exp-topo .btn-apres-exp { display: none; }
  .capa-galeria { padding: 10px 8px 0; }
  .faixa-capa { padding: 12px 10px; }
  .caderno-pagina, .capa-mosaico { padding-left: 12px; padding-right: 12px; }
  .vitrine-camada { padding: 16px 12px 24px; }
}

@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; }
}
"""


JS_ALBUM = """(function () {
  var CAPAS = [
    { id: "mosaico", alias: "m2", nome: "Mosaico de figurinhas", desc: "Grade 2×2 com progresso da coleção" },
    { id: "caderno", alias: "m1", nome: "Caderno de campo", desc: "Editorial com foto emoldurada" },
    { id: "vitrine", alias: "m3", nome: "Vitrine fotográfica", desc: "Foto em tela cheia e alto impacto" },
    { id: "colecionador", alias: "m4", nome: "Capa de colecionador", desc: "Livro de mesa com tríptico" },
    { id: "galeria", alias: "m5", nome: "Galeria limpa", desc: "Filtros e grade logo na entrada" }
  ];
  var ALIAS_CAPA = { m1: "caderno", m2: "mosaico", m3: "vitrine", m4: "colecionador", m5: "galeria" };
  var METAS = [10, 25, 50, 100, 250, 500, 1000, 1760];
  var LOTE_GRADE = 60;
  var SIGLAS_UF = {
    "acre": "AC", "alagoas": "AL", "amapa": "AP", "amazonas": "AM", "bahia": "BA",
    "ceara": "CE", "distrito federal": "DF", "espirito santo": "ES", "goias": "GO",
    "maranhao": "MA", "mato grosso": "MT", "mato grosso do sul": "MS", "minas gerais": "MG",
    "para": "PA", "paraiba": "PB", "parana": "PR", "pernambuco": "PE", "piaui": "PI",
    "rio de janeiro": "RJ", "rio grande do norte": "RN", "rio grande do sul": "RS",
    "rondonia": "RO", "roraima": "RR", "santa catarina": "SC", "sao paulo": "SP",
    "sergipe": "SE", "tocantins": "TO"
  };
  var MESES_CURTOS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
  var MESES_LONGOS = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"];
  var AVES_PADRAO = {
    papagaio: { src: "assets/capas/papagaio.webp", comum: "Papagaio-de-peito-roxo", sci: "Amazona vinacea", local: "Mata Atlântica", especial: true, selo: "Especial" },
    tucano:   { src: "assets/capas/tucano.webp",   comum: "Tucano-de-bico-verde",   sci: "Ramphastos dicolorus", local: "Mata Atlântica", especial: false, selo: "" },
    gralha:   { src: "assets/capas/gralha.webp",   comum: "Gralha-azul",            sci: "Cyanocorax caeruleus", local: "Mata Atlântica", especial: false, selo: "" },
    saira:    { src: "assets/capas/saira.webp",    comum: "Saíra-sete-cores",       sci: "Tangara seledon", local: "Mata Atlântica", especial: false, selo: "" },
    sabia:    { src: "assets/capas/sabia.webp",    comum: "Sabiá-laranjeira",       sci: "Turdus rufiventris", local: "Mata Atlântica", especial: false, selo: "" }
  };
  var IC = {
    lua: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3a7 7 0 0 0 9.79 9.79z"/></svg>',
    sol: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"/></svg>',
    capa: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="8" height="8" rx="1.5"/><rect x="13" y="3" width="8" height="8" rx="1.5"/><rect x="3" y="13" width="18" height="8" rx="1.5"/></svg>',
    lupa: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>',
    cal: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="17" rx="3"/><path d="M8 2v4M16 2v4M3 10h18"/></svg>',
    loc: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 0 1 16 0z"/><circle cx="12" cy="10" r="3"/></svg>',
    arv: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="5" r="2.5"/><circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="M12 7.5v4.5M12 12H6v3.5M12 12h6v3.5"/></svg>',
    esc: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l8 3v6c0 5-3.4 8-8 9-4.6-1-8-4-8-9V6l8-3z"/><path d="M9 12l2 2 4-4"/></svg>',
    est: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l2.7 5.5 6.1.9-4.4 4.3 1 6.1L12 16.9 6.6 19.8l1-6.1-4.4-4.3 6.1-.9L12 3z"/></svg>',
    cam: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/><path d="M3 17l9 5 9-5"/></svg>',
    vol: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg>'
  };

  var capaEl = document.getElementById("capa");
  var explorarEl = document.getElementById("explorar");
  var taxonomiaEl = document.getElementById("taxonomia");
  var familiaEl = document.getElementById("familia");
  var grade = document.getElementById("grade");
  var vazio = document.getElementById("estado-vazio");
  var semRes = document.getElementById("sem-resultados");
  var filtrosEl = document.getElementById("filtros");
  var buscaWrap = document.getElementById("busca-wrap");
  var campoBuscaGrade = document.getElementById("campo-busca");
  var contador = document.getElementById("contador");
  var tituloGrade = document.getElementById("titulo-grade");
  var breadcrumbGrade = document.getElementById("breadcrumb-grade");
  var filtroChip = document.getElementById("filtro-ativo-chip");
  var btnSlideshow = document.getElementById("btn-slideshow");
  var btnVoltarCapa = document.getElementById("btn-voltar-capa");
  var btnVoltarExplorar = document.getElementById("btn-voltar-explorar");
  var btnIrExplorarGrade = document.getElementById("btn-ir-explorar-grade");
  var carregarMaisWrap = document.getElementById("carregar-mais-wrap");
  var btnCarregarMais = document.getElementById("btn-carregar-mais");
  var albumMarcaSlot = document.getElementById("album-marca-slot");
  var albumControlesSlot = document.getElementById("album-controles-slot");
  var menuCapa = document.getElementById("menu-capa");
  var statusAnuncio = document.getElementById("status-anuncio");

  var modal = document.getElementById("modal");
  var modalImg = document.getElementById("modal-img");
  var modalNumero = document.getElementById("modal-numero");
  var modalSelos = document.getElementById("modal-selos");
  var modalNome = document.getElementById("modal-nome");
  var modalCientifico = document.getElementById("modal-cientifico");
  var modalTaxonomia = document.getElementById("modal-taxonomia");
  var modalDetalhes = document.getElementById("modal-detalhes");
  var modalConservacao = document.getElementById("modal-conservacao");
  var modalMapaLink = document.getElementById("modal-mapa-link");
  var modalNota = document.getElementById("modal-nota");

  var apres = document.getElementById("apresentacao");
  var apresImg = document.getElementById("apres-img");
  var apresNum = document.getElementById("apres-num");
  var apresNome = document.getElementById("apres-nome");
  var apresSci = document.getElementById("apres-sci");
  var apresLocal = document.getElementById("apres-local");
  var apresContador = document.getElementById("apres-contador");
  var apresPausa = document.getElementById("apres-pausa");

  var dadosAlbum = {
    titulo: capaEl.getAttribute("data-titulo") || "Meu álbum de aves",
    autor: capaEl.getAttribute("data-autor") || "",
    capa: { estilo: document.documentElement.getAttribute("data-capa") || "mosaico", foto_origem: "automatica" },
    figurinhas: []
  };
  var mapaBrasil = null;
  var mapaPromise = null;
  var catalogoFamilias = null;
  var catalogoFamiliasPromise = null;
  var figurinhas = [];
  var indiceBusca = [];
  var filtradas = [];
  var limiteGrade = LOTE_GRADE;
  var filtroChipGaleria = "todas";
  var filtroExplorar = null; // { tipo, valor, rotulo, origemCard }
  var termoGrade = "";
  var estiloAtual = "mosaico";
  var estiloPadraoAlbum = "mosaico";
  var visaoAtual = "capa"; // "capa" | "explorar" | "taxonomia" | "familia" | "grade"
  var familiaAtual = "";
  var somenteBrasilTax = true;
  var statusFiltroTax = "todas"; // "todas" | "colecionadas" | "faltam"
  var termoTax = "";
  var generoFiltroFam = "todos";
  var termoFam = "";
  var subVisaoExp = "hub"; // "hub" | "drill"
  var cardDrill = null;
  var abaDrill = null;
  var filtroDrill = "";
  var pontoMapaSel = null;
  var modoCards = "p1"; // "p1" | "p2"
  var termoExp = "";
  var acItens = [];
  var acAtivo = -1;
  var timerDebounce = null;
  var indiceModalLista = [];
  var indiceAtual = -1;
  var indiceApres = 0;
  var slidesLista = [];
  var timerSlide = null;
  var ultimoFoco = null;
  var ultimoBtnCapa = null;

  function storageGet(k) { try { return window.localStorage.getItem(k); } catch (_e) { return null; } }
  function storageSet(k, v) { try { window.localStorage.setItem(k, v); } catch (_e) {} }
  function storageDel(k) { try { window.localStorage.removeItem(k); } catch (_e) {} }

  function norm(s) {
    return String(s || "").normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase().trim();
  }
  function escHtml(s) {
    return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function destacar(texto, q) {
    var o = String(texto || "");
    var nq = norm(q);
    if (!nq) return escHtml(o);
    var i = norm(o).indexOf(nq);
    if (i < 0) return escHtml(o);
    return escHtml(o.slice(0, i)) + "<mark>" + escHtml(o.slice(i, i + nq.length)) + "</mark>" + escHtml(o.slice(i + nq.length));
  }
  function plural(n, sing, plur) { return n + " " + (n === 1 ? sing : plur); }
  function anunciar(msg) { if (statusAnuncio) statusAnuncio.textContent = msg; }

  function normCapa(v) {
    var k = String(v || "").trim().toLowerCase();
    if (ALIAS_CAPA[k]) return ALIAS_CAPA[k];
    for (var i = 0; i < CAPAS.length; i++) if (CAPAS[i].id === k) return k;
    return "mosaico";
  }

  function temaAtual() {
    var attr = document.documentElement.getAttribute("data-tema");
    if (attr === "claro" || attr === "escuro") return attr;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "escuro" : "claro";
  }

  function atualizarBotoesTema() {
    var escuro = temaAtual() === "escuro";
    var rotulo = escuro ? "Modo claro" : "Modo escuro";
    var btns = document.querySelectorAll(".btn-tema-topo");
    for (var i = 0; i < btns.length; i++) {
      btns[i].setAttribute("aria-label", rotulo);
      btns[i].setAttribute("title", rotulo);
      btns[i].innerHTML = '<span class="btn-icone">' + (escuro ? IC.sol : IC.lua) + '</span><span class="btn-tema-texto">' + rotulo + "</span>";
    }
  }

  function aplicarTema(tema, persistir) {
    var t = tema === "escuro" ? "escuro" : "claro";
    document.documentElement.setAttribute("data-tema", t);
    if (persistir) storageSet("ibirder_stamps_tema", t);
    atualizarBotoesTema();
  }

  function initTema() {
    var params = new URLSearchParams(window.location.search);
    var pTema = params.get("tema");
    if (pTema === "claro" || pTema === "escuro") { aplicarTema(pTema, false); return; }
    var salvo = storageGet("ibirder_stamps_tema");
    if (salvo === "claro" || salvo === "escuro") { aplicarTema(salvo, false); return; }
    atualizarBotoesTema();
  }

  function resolverCapaInicial(padrao) {
    estiloPadraoAlbum = normCapa(padrao);
    var params = new URLSearchParams(window.location.search);
    var pCapa = params.get("capa");
    if (pCapa) return normCapa(pCapa);
    var salva = storageGet("ibirder_stamps_capa");
    var baseSalva = storageGet("ibirder_stamps_capa_base");
    if (salva && baseSalva === estiloPadraoAlbum) return normCapa(salva);
    return estiloPadraoAlbum;
  }

  function el(tag, cls, texto) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (texto !== undefined && texto !== null) node.textContent = texto;
    return node;
  }

  function fmtNumero(n) { return "#" + String(n || 0).padStart(3, "0"); }

  function fmtData(s) {
    var m = /^(\\d{4})-(\\d{2})-(\\d{2})/.exec(String(s || ""));
    return m ? (m[3] + "/" + m[2] + "/" + m[1]) : String(s || "").slice(0, 10);
  }

  function fmtLocal(local) {
    if (!local) return "";
    var partes = [];
    if (local.municipio && !local.municipio_ocultado) partes.push(local.municipio);
    if (local.estado) partes.push(local.estado);
    if (local.bioma) partes.push(local.bioma);
    if (local.municipio_ocultado) partes.push("local protegido");
    return partes.join(" · ");
  }

  function rotuloCientifico(f) {
    if (!f) return "";
    var n = String(f.nome_cientifico || "").trim();
    if (f.rank === "genero" && n && n.toLowerCase().indexOf(" sp") < 0) return n + " sp.";
    return n;
  }

  function ufDe(estado) {
    var n = norm(estado);
    return SIGLAS_UF[n] || "";
  }

  // Retrocompatível com album.json schema v1
  function normalizarFigurinha(raw) {
    var f = Object.assign({}, raw || {});
    var sci = String(f.nome_cientifico || "").trim();
    var rank = f.rank || "especie";
    var genero = f.genero || "";
    if (!genero && (rank === "especie" || rank === "genero") && sci) {
      genero = sci.split(/\\s+/)[0] || "";
    }
    if (rank === "familia" || rank === "ordem") genero = "";
    f.rank = rank;
    f.genero = genero;

    var cons = f.conservacao && typeof f.conservacao === "object" ? Object.assign({}, f.conservacao) : {};
    var motivoLow = norm(f.motivo_especial || "");
    if (!cons.mma_sigla && motivoLow.indexOf("mma:") >= 0) {
      var mm = /mma:\\s*([a-z() ]+)/i.exec(f.motivo_especial || "");
      if (mm) cons.mma_sigla = mm[1].trim().toUpperCase();
    }
    if (!cons.iucn_sigla && motivoLow.indexOf("iucn:") >= 0) {
      var mi = /iucn:\\s*([a-z]+)/i.exec(f.motivo_especial || "");
      if (mi) cons.iucn_sigla = mi[1].trim().toUpperCase();
    }
    if (!Array.isArray(cons.anexos_cites)) {
      cons.anexos_cites = motivoLow.indexOf("cites anexo i") >= 0 ? ["I"] : [];
    }
    var ameacada = Boolean(
      cons.ameacada ||
      ["CR (PEX)", "CR", "EN", "VU", "EW", "EX", "RE"].indexOf(cons.mma_sigla || "") >= 0 ||
      ["CR", "EN", "VU", "EW", "EX"].indexOf(cons.iucn_sigla || "") >= 0
    );
    cons.ameacada = ameacada;
    f.conservacao = cons;

    if (!f.endemismo && motivoLow.indexOf("endemic") >= 0) f.endemismo = "endemica";
    if (!f.ocorrencia_brasil && f.endemismo === "endemica") f.ocorrencia_brasil = "Endêmica do Brasil";

    if (!Array.isArray(f.selos)) {
      var s = [];
      if (f.endemismo === "endemica") s.push("Endêmica do Brasil");
      if (cons.mma_sigla) s.push("Ameaçada (MMA: " + cons.mma_sigla + ")");
      if (cons.iucn_sigla && ["CR", "EN", "VU", "EW", "EX"].indexOf(cons.iucn_sigla) >= 0) s.push("Ameaçada (IUCN: " + cons.iucn_sigla + ")");
      if (cons.anexos_cites.indexOf("I") >= 0) s.push("CITES Anexo I");
      if (!s.length && f.especial && f.motivo_especial) s.push(f.motivo_especial);
      f.selos = s;
    }
    f.favorita = Boolean(f.favorita);
    f.local = f.local && typeof f.local === "object" ? Object.assign({}, f.local) : {};
    if (!f.local.tipo_area && f.local.bioma) f.local.tipo_area = "bioma_terrestre";
    return f;
  }

  function ehPremiada(f) {
    return Boolean(f.especial || f.favorita || f.endemismo === "endemica" || (f.conservacao && (f.conservacao.ameacada || (f.conservacao.anexos_cites || []).indexOf("I") >= 0)));
  }

  function rotuloSeloCurto(f) {
    if (!f) return "";
    var s = f.selos || [];
    if (f.conservacao && f.conservacao.mma_sigla) return f.conservacao.mma_sigla;
    if (f.conservacao && (f.conservacao.anexos_cites || []).indexOf("I") >= 0) return "CITES I";
    if (f.endemismo === "endemica") return "Endêmica";
    if (f.favorita) return "Favorita";
    if (s.length) {
      var low = norm(s[0]);
      if (low.indexOf("ameacada") >= 0) return "Ameaçada";
      if (low.indexOf("endemic") >= 0) return "Endêmica";
      return "Especial";
    }
    return f.especial ? "Especial" : "";
  }

  function estacaoSul(mesStr) {
    var m = parseInt(mesStr, 10);
    if (!m) return "Sem data";
    if (m === 12 || m <= 2) return "Verão";
    if (m <= 5) return "Outono";
    if (m <= 8) return "Inverno";
    return "Primavera";
  }

  function contarPor(lista, fnChave) {
    var mapa = {};
    lista.forEach(function (f) {
      var k = fnChave(f);
      if (!k) return;
      if (!mapa[k]) mapa[k] = [];
      mapa[k].push(f);
    });
    return mapa;
  }

  function contarEspeciesUnicas(lista) {
    var s = {};
    lista.forEach(function (f) {
      if (f.rank === "especie" || !f.rank) {
        var k = norm(f.nome_cientifico || f.id);
        if (k) s[k] = true;
      }
    });
    return Object.keys(s).length;
  }

  function calcularMetricas() {
    var especies = {}, biomas = {}, areasExtras = {}, estados = {}, muns = {}, ordens = {}, familias = {}, generos = {};
    var ameacadasEsp = {}, citesIEsp = {}, endemicas = 0, favoritas = 0, premiadas = 0, protegidas = 0;
    var anos = {}, meses = {}, comNota = 0, semData = 0, acimaEspecie = 0;
    var espCont = {};

    figurinhas.forEach(function (f) {
      var rank = f.rank || "especie";
      if (rank === "especie") {
        var kEsp = norm(f.nome_cientifico || f.id);
        if (kEsp) { especies[kEsp] = true; espCont[kEsp] = (espCont[kEsp] || 0) + 1; }
      } else {
        acimaEspecie += 1;
      }
      if (f.ordem) ordens[f.ordem] = true;
      if (f.familia) familias[f.familia] = true;
      if (f.genero) generos[f.genero] = true;
      var l = f.local || {};
      if (l.bioma) {
        if (l.tipo_area === "zona_costeira_marinha" || l.tipo_area === "agua_continental") areasExtras[l.bioma] = true;
        else biomas[l.bioma] = true;
      }
      if (l.estado) estados[l.estado] = true;
      if (l.municipio && !l.municipio_ocultado) muns[l.municipio] = true;
      if (l.municipio_ocultado) protegidas += 1;

      var c = f.conservacao || {};
      if (c.ameacada) ameacadasEsp[norm(f.nome_cientifico || f.id)] = true;
      if ((c.anexos_cites || []).indexOf("I") >= 0) citesIEsp[norm(f.nome_cientifico || f.id)] = true;
      if (f.endemismo === "endemica") endemicas += 1;
      if (f.favorita) favoritas += 1;
      if (ehPremiada(f)) premiadas += 1;

      if (f.data_foto) {
        var a = String(f.data_foto).slice(0, 4);
        var ms = String(f.data_foto).slice(0, 7);
        if (/^\\d{4}$/.test(a)) anos[a] = true;
        if (/^\\d{4}-\\d{2}$/.test(ms)) meses[ms] = true;
      } else {
        semData += 1;
      }
      if (f.nota && String(f.nota).trim()) comNota += 1;
    });

    var nEsp = Object.keys(especies).length;
    var nBio = Object.keys(biomas).length;
    var anosOrd = Object.keys(anos).sort();
    var faixaAnos = anosOrd.length === 0 ? "Sem datas" : (anosOrd.length === 1 ? anosOrd[0] : (anosOrd[0] + " – " + anosOrd[anosOrd.length - 1]));
    var variasFotos = figurinhas.filter(function (f) { return f.rank === "especie" && espCont[norm(f.nome_cientifico || f.id)] > 1; }).length;
    var meta = METAS[METAS.length - 1];
    for (var i = 0; i < METAS.length; i++) if (nEsp < METAS[i]) { meta = METAS[i]; break; }
    var pct = meta > 0 ? Math.min(100, Math.round((nEsp / meta) * 100)) : 0;

    return {
      totalFigurinhas: figurinhas.length,
      totalEspecies: nEsp,
      totalBiomas: nBio,
      totalAreasExtras: Object.keys(areasExtras).length,
      totalEstados: Object.keys(estados).length,
      totalMunicipios: Object.keys(muns).length,
      totalProtegidas: protegidas,
      totalOrdens: Object.keys(ordens).length,
      totalFamilias: Object.keys(familias).length,
      totalGeneros: Object.keys(generos).length,
      totalAmeacadas: Object.keys(ameacadasEsp).length,
      totalCitesI: Object.keys(citesIEsp).length,
      totalEndemicas: endemicas,
      totalFavoritas: favoritas,
      totalEspeciais: premiadas,
      totalAnos: anosOrd.length,
      faixaAnos: faixaAnos,
      totalMeses: Object.keys(meses).length,
      semData: semData,
      comNota: comNota,
      variasFotos: variasFotos,
      acimaEspecie: acimaEspecie,
      meta: meta,
      pct: pct
    };
  }

  function ordenarPorNumero(lista) {
    return lista.slice().sort(function (a, b) { return (Number(a.numero) || 0) - (Number(b.numero) || 0); });
  }
  function proximoNumero() {
    var max = 0;
    figurinhas.forEach(function (f) { var n = Number(f.numero) || 0; if (n > max) max = n; });
    return max + 1;
  }

  function listaFotosUsuario() {
    var c = dadosAlbum.capa || {};
    if (c.foto_origem !== "personalizada") return [];
    var legenda = c.legenda || dadosAlbum.titulo || "Foto de capa";
    var sub = c.autor_foto ? ("Foto de " + c.autor_foto) : (dadosAlbum.autor ? ("Foto de " + dadosAlbum.autor) : "Foto de capa");
    var brutas = Array.isArray(c.fotos) && c.fotos.length ? c.fotos : (c.foto_hd || c.foto_thumb ? [c] : []);
    return brutas.map(function (entry) {
      return { origem: "personalizada", src: entry.foto_hd || entry.foto_thumb, thumb: entry.foto_thumb || entry.foto_hd, comum: legenda, sci: sub, local: "", selo: "Capa", badgeTipo: "capa", especial: false, figurinha: null };
    });
  }

  function fotoFigurinhaCapa() {
    var c = dadosAlbum.capa || {};
    if (c.foto_origem !== "figurinha" || !c.figurinha_id) return null;
    for (var i = 0; i < figurinhas.length; i++) {
      if (figurinhas[i].id === c.figurinha_id) {
        var fg = figurinhas[i];
        return { origem: "figurinha", src: fg.hd || fg.thumb, thumb: fg.thumb || fg.hd, numero: fg.numero, comum: fg.nome_comum || fg.nome_cientifico || "Espécie", sci: rotuloCientifico(fg), local: fmtLocal(fg.local), selo: rotuloSeloCurto(fg), badgeTipo: "especial", especial: ehPremiada(fg), figurinha: fg };
      }
    }
    return null;
  }

  function itemDeFigurinha(fg) {
    return { origem: "figurinha", src: fg.thumb || fg.hd, hd: fg.hd || fg.thumb, numero: fg.numero, comum: fg.nome_comum || fg.nome_cientifico || "Espécie", sci: rotuloCientifico(fg), local: fmtLocal(fg.local), selo: rotuloSeloCurto(fg), badgeTipo: "especial", especial: ehPremiada(fg), figurinha: fg };
  }
  function itemPadrao(chave) {
    var a = AVES_PADRAO[chave];
    return { origem: "padrao", src: a.src, hd: a.src, comum: a.comum, sci: a.sci, local: a.local, selo: a.selo, badgeTipo: "especial", especial: a.especial, figurinha: null };
  }
  function fotoPrincipal(padraoChave) {
    var user = listaFotosUsuario();
    if (user.length) return user[0];
    var fig = fotoFigurinhaCapa();
    if (fig) return fig;
    return itemPadrao(padraoChave);
  }

  function atualizarHash(push) {
    try {
      var alvo = "#capa";
      if (visaoAtual === "explorar") alvo = "#explorar";
      else if (visaoAtual === "taxonomia") alvo = "#taxonomia";
      else if (visaoAtual === "familia" && familiaAtual) alvo = "#taxonomia/" + encodeURIComponent(familiaAtual);
      else if (visaoAtual === "grade") alvo = "#album";
      if (window.location.hash !== alvo) {
        if (push && window.history && window.history.pushState) window.history.pushState(null, "", alvo);
        else if (window.history && window.history.replaceState) window.history.replaceState(null, "", alvo);
        else window.location.hash = alvo;
      }
    } catch (_e) {}
  }

  function parsearHash(h) {
    var s = String(h || "").trim();
    if (s === "#explorar") return { visao: "explorar", familia: "" };
    if (s === "#taxonomia" || s === "#taxonomia/") return { visao: "taxonomia", familia: "" };
    if (s.indexOf("#taxonomia/") === 0) {
      var famRaw = s.slice("#taxonomia/".length).split("?")[0];
      try { famRaw = decodeURIComponent(famRaw); } catch (_e) {}
      famRaw = famRaw.replace(/[^A-Za-z-]/g, "");
      if (famRaw) return { visao: "familia", familia: famRaw };
      return { visao: "taxonomia", familia: "" };
    }
    if (s === "#album" && estiloAtual !== "galeria") return { visao: "grade", familia: "" };
    return { visao: "capa", familia: "" };
  }

  function definirVisao(visao, opcoes) {
    opcoes = opcoes || {};
    if (visao === "explorar" && figurinhas.length === 0 && !opcoes.forcar) {
      visao = "grade";
    }
    var permitidas = { capa: true, explorar: true, taxonomia: true, familia: true, grade: true };
    visaoAtual = permitidas[visao] ? visao : "capa";
    if (visaoAtual === "familia" && opcoes.familia) {
      familiaAtual = String(opcoes.familia);
    }
    document.documentElement.setAttribute("data-visao", visaoAtual);
    if (!opcoes.semHash) atualizarHash(!opcoes.viaHash);
    if (visaoAtual === "explorar") {
      if (opcoes.subVisao) subVisaoExp = opcoes.subVisao;
      if (opcoes.card !== undefined) cardDrill = opcoes.card;
      if (opcoes.aba !== undefined) abaDrill = opcoes.aba;
      renderExplorar();
      window.scrollTo(0, 0);
      var h = explorarEl.querySelector("h1");
      if (h && h.focus && !opcoes.semFoco) h.focus();
    } else if (visaoAtual === "taxonomia") {
      renderTaxonomia();
      window.scrollTo(0, 0);
      var ht = taxonomiaEl.querySelector("h1");
      if (ht && ht.focus && !opcoes.semFoco) ht.focus();
    } else if (visaoAtual === "familia") {
      renderFamilia();
      window.scrollTo(0, 0);
      var hf = familiaEl.querySelector("h1");
      if (hf && hf.focus && !opcoes.semFoco) hf.focus();
    } else if (visaoAtual === "grade") {
      limiteGrade = LOTE_GRADE;
      renderFiltros();
      renderGrade();
      window.scrollTo(0, 0);
      if (!opcoes.semFoco && tituloGrade && tituloGrade.focus && estiloAtual !== "galeria") tituloGrade.focus();
    } else {
      window.scrollTo(0, 0);
    }
  }

  function abrirPaginaFamilia(famId) {
    if (!famId) { definirVisao("taxonomia"); return; }
    generoFiltroFam = "todos";
    termoFam = "";
    definirVisao("familia", { familia: famId });
  }

  function criarMarca(variante) {
    var a = el("a", "marca-wrap");
    a.href = "#capa";
    a.setAttribute("aria-label", "iBirder Stamps");
    a.addEventListener("click", function (ev) {
      ev.preventDefault();
      if (estiloAtual !== "galeria") definirVisao("capa");
      else { filtroExplorar = null; filtroChipGaleria = "todas"; definirVisao("capa"); }
    });
    if (variante === "branco") {
      var imgB = el("img", "marca-logo");
      imgB.src = "assets/marca/ibirder_lockup_horizontal_1cor_branco.svg";
      imgB.alt = "iBirder";
      a.appendChild(imgB);
    } else {
      var l1 = el("img", "marca-logo logo-claro");
      l1.src = "assets/marca/ibirder_lockup_horizontal_sem_slogan_claro.svg";
      l1.alt = "iBirder";
      var l2 = el("img", "marca-logo logo-escuro");
      l2.src = "assets/marca/ibirder_lockup_horizontal_sem_slogan_escuro.svg";
      l2.alt = "iBirder";
      a.appendChild(l1);
      a.appendChild(l2);
    }
    var div = el("span", "marca-divisor");
    div.setAttribute("aria-hidden", "true");
    a.appendChild(div);
    a.appendChild(el("span", "marca-modulo", "Stamps"));
    return a;
  }

  function criarControlesTopo(classeExtra, incluirIds, rotuloCapa) {
    var wrap = el("div", "topo-controles");
    var btnCapa = el("button", "btn btn-fantasma btn-capa-topo" + (classeExtra ? " " + classeExtra : ""));
    btnCapa.type = "button";
    if (incluirIds) btnCapa.id = "btn-capa";
    btnCapa.setAttribute("aria-haspopup", "menu");
    btnCapa.setAttribute("aria-expanded", "false");
    btnCapa.setAttribute("aria-controls", "menu-capa");
    btnCapa.setAttribute("aria-label", "Trocar estilo da capa");
    btnCapa.innerHTML = '<span class="btn-icone">' + IC.capa + "</span><span>" + escHtml(rotuloCapa || "Capa") + "</span>";
    btnCapa.addEventListener("click", function (ev) { ev.stopPropagation(); alternarMenuCapa(btnCapa); });

    var btnTema = el("button", "btn btn-fantasma btn-tema-topo" + (classeExtra ? " " + classeExtra : ""));
    btnTema.type = "button";
    if (incluirIds) btnTema.id = "btn-tema";
    btnTema.addEventListener("click", function () { aplicarTema(temaAtual() === "escuro" ? "claro" : "escuro", true); });

    wrap.appendChild(btnCapa);
    wrap.appendChild(btnTema);
    return wrap;
  }

  function criarAcoesHero(rotuloAbrir, classePrim, rotuloApres, classeSec) {
    var acoes = el("div", "acoes");
    var btnAbrir = el("button", "btn " + (classePrim || "btn-primario"), rotuloAbrir || "Abrir álbum");
    btnAbrir.type = "button";
    btnAbrir.addEventListener("click", function () {
      if (figurinhas.length >= 6) {
        subVisaoExp = "hub";
        cardDrill = null;
        definirVisao("explorar");
      } else {
        filtroExplorar = null;
        definirVisao("grade");
      }
    });
    acoes.appendChild(btnAbrir);

    var btnApres = el("button", "btn " + (classeSec || "btn-secundario"), rotuloApres || "Apresentação");
    btnApres.type = "button";
    btnApres.addEventListener("click", function () { abrirApresentacao(0, figurinhas); });
    acoes.appendChild(btnApres);
    return acoes;
  }

  function criarVazia(num, texto) {
    var div = el("div", "fig-vazia");
    var s1 = el("img", "vazia-simbolo logo-claro");
    s1.src = "assets/marca/ibirder_simbolo.svg"; s1.alt = ""; s1.setAttribute("aria-hidden", "true");
    var s2 = el("img", "vazia-simbolo logo-escuro");
    s2.src = "assets/marca/ibirder_simbolo_escuro.svg"; s2.alt = ""; s2.setAttribute("aria-hidden", "true");
    div.appendChild(s1);
    div.appendChild(s2);
    div.appendChild(el("span", "vazia-num", fmtNumero(num)));
    div.appendChild(el("span", "vazia-texto", texto || "Espaço livre para sua próxima foto"));
    return div;
  }

  /* ==================================================================
     CAPAS m1..m5 (fiéis aos mockups aprovados)
     ================================================================== */
  function renderCaderno(m) {
    var sec = el("section", "capa-caderno");
    var lombada = el("div", "lombada"); lombada.setAttribute("aria-hidden", "true"); sec.appendChild(lombada);
    var page = el("div", "caderno-pagina");
    var topo = el("header", "caderno-topo");
    topo.appendChild(criarMarca());
    topo.appendChild(criarControlesTopo("", true));
    page.appendChild(topo);

    var miolo = el("div", "caderno-miolo");
    var ed = el("div", "caderno-editorial");
    ed.appendChild(el("p", "sobtitulo", "Álbum de figurinhas"));
    ed.appendChild(el("h1", "", dadosAlbum.titulo));
    ed.appendChild(el("p", "caderno-autor", dadosAlbum.autor ? ("Coleção de " + dadosAlbum.autor) : "Álbum online de figurinhas de aves"));
    ed.appendChild(el("p", "caderno-desc", "Registros fotográficos reunidos em páginas temáticas, com mapa interativo e proteção de localização para espécies ameaçadas."));

    var met = el("div", "caderno-metricas");
    var sp1 = el("span"); sp1.appendChild(el("strong", "", String(m.totalEspecies))); sp1.appendChild(document.createTextNode(m.totalEspecies === 1 ? " espécie" : " espécies")); met.appendChild(sp1);
    if (m.totalBiomas > 0) { met.appendChild(el("span", "sep", "·")); var sp2 = el("span"); sp2.appendChild(el("strong", "", String(m.totalBiomas))); sp2.appendChild(document.createTextNode(m.totalBiomas === 1 ? " bioma" : " biomas")); met.appendChild(sp2); }
    if (m.totalEspeciais > 0) { met.appendChild(el("span", "sep", "·")); var sp3 = el("span"); sp3.appendChild(el("strong", "", String(m.totalEspeciais))); sp3.appendChild(document.createTextNode(m.totalEspeciais === 1 ? " especial" : " especiais")); met.appendChild(sp3); }
    ed.appendChild(met);
    ed.appendChild(criarAcoesHero("Abrir álbum", "btn-primario", "Apresentação", "btn-secundario"));
    miolo.appendChild(ed);

    var fp = fotoPrincipal("papagaio");
    var mold = el("figure", "caderno-moldura");
    var fw = el("div", "caderno-foto-wrap");
    var img = el("img"); img.src = fp.src; img.alt = fp.comum; fw.appendChild(img);
    mold.appendChild(fw);
    var leg = el("figcaption", "caderno-legenda");
    var lt = el("span", "caderno-legenda-texto");
    if (fp.origem === "personalizada") {
      lt.appendChild(el("strong", "", fp.comum));
      if (fp.sci) lt.appendChild(document.createTextNode(" · " + fp.sci));
    } else if (fp.origem === "figurinha") {
      lt.appendChild(el("strong", "", fmtNumero(fp.numero)));
      lt.appendChild(document.createTextNode(" · " + fp.comum));
      if (fp.sci) { lt.appendChild(document.createTextNode(" · ")); lt.appendChild(el("span", "cientifico", fp.sci)); }
    } else {
      lt.appendChild(el("strong", "", fp.comum));
      lt.appendChild(document.createTextNode(" · "));
      lt.appendChild(el("span", "cientifico", fp.sci));
    }
    leg.appendChild(lt);
    if (fp.selo) leg.appendChild(el("span", fp.badgeTipo === "capa" ? "selo-capa" : "selo-especial", fp.selo));
    mold.appendChild(leg);
    miolo.appendChild(mold);
    page.appendChild(miolo);

    var rod = el("div", "caderno-rodape");
    rod.appendChild(el("span", "", m.totalEspecies + " de " + m.meta + " espécies · " + m.pct + "%"));
    rod.appendChild(el("span", "", "Proteção ativa em ameaçadas"));
    page.appendChild(rod);
    sec.appendChild(page);
    return sec;
  }

  function renderMosaico(m) {
    var sec = el("section", "capa-mosaico");
    var topo = el("header", "topo");
    topo.appendChild(criarMarca());
    topo.appendChild(criarControlesTopo("", true));
    sec.appendChild(topo);

    var hero = el("div", "mosaico-hero");
    var txt = el("div", "mosaico-texto");
    txt.appendChild(el("h1", "", dadosAlbum.titulo));
    txt.appendChild(el("p", "mosaico-autor", dadosAlbum.autor ? ("Coleção de " + dadosAlbum.autor) : "Álbum online de figurinhas de aves"));

    var prog = el("div", "progresso-bloco");
    var pt = el("div", "progresso-topo");
    var psp = el("span"); psp.appendChild(el("strong", "", String(m.totalEspecies))); psp.appendChild(document.createTextNode(" de " + m.meta + " espécies")); pt.appendChild(psp);
    pt.appendChild(el("span", "progresso-pct", m.pct + "%"));
    var trilha = el("div", "progresso-linha"); trilha.setAttribute("role", "progressbar"); trilha.setAttribute("aria-valuenow", String(m.pct)); trilha.setAttribute("aria-valuemin", "0"); trilha.setAttribute("aria-valuemax", "100");
    var bar = el("div", "progresso-barra"); bar.style.width = m.pct + "%"; if (m.totalEspecies > 0) bar.style.minWidth = "4px";
    trilha.appendChild(bar);
    prog.appendChild(pt); prog.appendChild(trilha);
    var extras = [];
    if (m.totalBiomas > 0) extras.push(plural(m.totalBiomas, "bioma registrado", "biomas registrados"));
    if (m.totalEspeciais > 0) extras.push(plural(m.totalEspeciais, "figurinha especial", "figurinhas especiais"));
    prog.appendChild(el("span", "progresso-extra", extras.length ? extras.join(" · ") : "Pronto para colar sua primeira figurinha"));
    txt.appendChild(prog);
    txt.appendChild(criarAcoesHero("Abrir álbum", "btn-primario", "Apresentação", "btn-secundario"));
    hero.appendChild(txt);

    var gradeM = el("div", "mosaico-grade");
    var slots = [];
    var user = listaFotosUsuario();
    var figCapa = fotoFigurinhaCapa();
    var ordenadas = ordenarPorNumero(figurinhas);

    if (user.length) {
      slots = user.slice(0, 3);
    } else if (figCapa) {
      slots.push(figCapa);
      ordenadas.filter(function (f) { return f.id !== figCapa.figurinha.id; }).slice(0, 2).forEach(function (f) { slots.push(itemDeFigurinha(f)); });
    } else {
      ordenadas.slice(0, 3).forEach(function (f) { slots.push(itemDeFigurinha(f)); });
    }
    var padroes = ["tucano", "papagaio", "gralha"];
    var idxP = 0;
    while (slots.length < 3) { slots.push(itemPadrao(padroes[idxP % padroes.length])); idxP += 1; }

    slots.forEach(function (it) {
      var ehBotao = it.origem === "figurinha" && it.figurinha;
      var card = el(ehBotao ? "button" : "article", "fig-m2" + (it.especial ? " especial" : ""));
      if (ehBotao) {
        card.type = "button";
        card.addEventListener("click", function () { abrirModalLista([it.figurinha], 0); });
      }
      var fw = el("div", "fig-m2-foto");
      var img = el("img"); img.src = it.thumb || it.src; img.alt = it.comum; fw.appendChild(img);
      var badges = el("div", "fig-m2-badges");
      if (it.origem === "personalizada") badges.appendChild(el("span", "selo-capa", "Capa"));
      else if (it.origem === "figurinha") badges.appendChild(el("span", "selo-num", fmtNumero(it.numero)));
      else badges.appendChild(el("span"));
      if (it.selo && it.origem !== "personalizada") badges.appendChild(el("span", "selo-especial", it.selo));
      fw.appendChild(badges);
      var info = el("div", "fig-m2-info");
      info.appendChild(el("p", "fig-m2-nome", it.comum));
      if (it.sci) info.appendChild(el("p", "fig-m2-sci", it.sci));
      card.appendChild(fw);
      card.appendChild(info);
      gradeM.appendChild(card);
    });
    gradeM.appendChild(criarVazia(proximoNumero(), "Espaço livre para sua próxima foto"));
    hero.appendChild(gradeM);
    sec.appendChild(hero);

    var rod = el("div", "mosaico-rodape");
    rod.appendChild(el("span", "", "Álbum de figurinhas · " + plural(m.totalEspecies, "espécie", "espécies")));
    rod.appendChild(el("span", "", "Proteção ativa em ameaçadas"));
    sec.appendChild(rod);
    return sec;
  }

  function renderVitrine(m) {
    var fp = fotoPrincipal("gralha");
    var sec = el("section", "capa-vitrine");
    var bg = el("img", "vitrine-fundo"); bg.src = fp.src; bg.alt = fp.comum; sec.appendChild(bg);
    var scrim = el("div", "vitrine-scrim"); scrim.setAttribute("aria-hidden", "true"); sec.appendChild(scrim);

    var camada = el("div", "vitrine-camada");
    var topo = el("header", "vitrine-topo");
    topo.appendChild(criarMarca("branco"));
    topo.appendChild(criarControlesTopo("btn-tema-foto", true));
    camada.appendChild(topo);

    var rod = el("div", "vitrine-rodape");
    var bloco = el("div", "vitrine-bloco");
    bloco.appendChild(el("p", "vitrine-sub-topo", "Álbum de figurinhas"));
    bloco.appendChild(el("h1", "", dadosAlbum.titulo));
    bloco.appendChild(el("p", "vitrine-autor", dadosAlbum.autor ? ("Coleção de " + dadosAlbum.autor) : "Álbum online de aves"));
    var res = el("p", "vitrine-resumo");
    res.appendChild(el("strong", "", String(m.totalFigurinhas)));
    res.appendChild(document.createTextNode((m.totalFigurinhas === 1 ? " figurinha" : " figurinhas") + " · "));
    if (m.totalBiomas > 0) { res.appendChild(el("strong", "", String(m.totalBiomas))); res.appendChild(document.createTextNode((m.totalBiomas === 1 ? " bioma" : " biomas") + " · ")); }
    if (m.totalEspeciais > 0) { res.appendChild(el("strong", "", String(m.totalEspeciais))); res.appendChild(document.createTextNode(" especiais · ")); }
    res.appendChild(document.createTextNode("Proteção ativa"));
    bloco.appendChild(res);
    bloco.appendChild(criarAcoesHero("Folhear álbum", "btn-foto-primario", "Apresentação na TV", "btn-foto-sec"));
    rod.appendChild(bloco);

    var cred = el("aside", "vitrine-credito");
    if (fp.origem === "personalizada") {
      cred.appendChild(el("strong", "", fp.comum));
      cred.appendChild(el("span", "", fp.sci || "Foto de capa"));
    } else {
      cred.appendChild(el("strong", "", fp.origem === "figurinha" ? (fp.comum + " · " + fmtNumero(fp.numero)) : fp.comum));
      var sub = el("span");
      sub.appendChild(el("span", "cientifico", fp.sci));
      if (fp.local) sub.appendChild(document.createTextNode(" · " + fp.local));
      cred.appendChild(sub);
    }
    rod.appendChild(cred);
    camada.appendChild(rod);
    sec.appendChild(camada);
    return sec;
  }

  function renderColecionador(m) {
    var sec = el("section", "capa-colecionador");
    var barra = el("div", "colec-barra-topo");
    barra.appendChild(criarControlesTopo("", true));
    sec.appendChild(barra);

    var livro = el("div", "livro");
    var lw = el("div", "logo-vert-wrap");
    var lv1 = el("img", "logo-vert logo-claro"); lv1.src = "assets/marca/ibirder_lockup_vertical_sem_slogan_claro.svg"; lv1.alt = "iBirder";
    var lv2 = el("img", "logo-vert logo-escuro"); lv2.src = "assets/marca/ibirder_lockup_vertical_sem_slogan_escuro.svg"; lv2.alt = "iBirder";
    lw.appendChild(lv1); lw.appendChild(lv2); lw.appendChild(el("span", "logo-stamps", "Stamps"));
    livro.appendChild(lw);

    var user = listaFotosUsuario();
    var figCapa = fotoFigurinhaCapa();
    var ordenadas = ordenarPorNumero(figurinhas);
    var itens = [];
    if (user.length === 1) itens = [itemPadrao("tucano"), user[0], itemPadrao("saira")];
    else if (user.length === 2) itens = [user[0], user[1], itemPadrao("saira")];
    else if (user.length >= 3) itens = user.slice(0, 3);
    else if (figCapa) {
      var outras = ordenadas.filter(function (f) { return f.id !== figCapa.figurinha.id; });
      itens = [outras[0] ? itemDeFigurinha(outras[0]) : itemPadrao("tucano"), figCapa, outras[1] ? itemDeFigurinha(outras[1]) : itemPadrao("saira")];
    } else itens = [itemPadrao("tucano"), itemPadrao("papagaio"), itemPadrao("saira")];

    var trip = el("section", "triptico");
    itens.forEach(function (it) {
      var fig = el("figure", "painel-ave");
      var img = el("img"); img.src = it.thumb || it.src; img.alt = it.comum; fig.appendChild(img);
      var cap = el("figcaption");
      cap.appendChild(el("span", "painel-ave-comum", it.comum));
      if (it.sci) cap.appendChild(el("span", "painel-ave-sci", it.sci));
      fig.appendChild(cap);
      trip.appendChild(fig);
    });
    livro.appendChild(trip);

    var cab = el("div", "colec-cabeca");
    cab.appendChild(el("h1", "", dadosAlbum.titulo));
    cab.appendChild(el("p", "colec-subtitulo", dadosAlbum.autor ? ("Álbum de figurinhas · Coleção de " + dadosAlbum.autor) : "Álbum de figurinhas de aves"));
    livro.appendChild(cab);
    livro.appendChild(criarAcoesHero("Abrir álbum", "btn-primario", "Apresentação", "btn-secundario"));

    var rod = el("div", "linha-edicao");
    var r1 = el("span"); r1.appendChild(el("strong", "", String(m.totalFigurinhas))); r1.appendChild(document.createTextNode(" figurinhas · meta " + m.meta)); rod.appendChild(r1);
    if (m.totalBiomas > 0 || m.totalEspeciais > 0) {
      var r2 = el("span");
      if (m.totalBiomas > 0) { r2.appendChild(el("strong", "", String(m.totalBiomas))); r2.appendChild(document.createTextNode(m.totalBiomas === 1 ? " bioma" : " biomas")); }
      if (m.totalBiomas > 0 && m.totalEspeciais > 0) r2.appendChild(document.createTextNode(" · "));
      if (m.totalEspeciais > 0) { r2.appendChild(el("strong", "", String(m.totalEspeciais))); r2.appendChild(document.createTextNode(m.totalEspeciais === 1 ? " especial" : " especiais")); }
      rod.appendChild(r2);
    }
    rod.appendChild(el("span", "", "Edição Brasil"));
    livro.appendChild(rod);

    sec.appendChild(livro);
    return sec;
  }

  function renderGaleria(m) {
    var sec = el("section", "capa-galeria");
    var faixa = el("div", "faixa-capa");
    var topo = el("header", "topo");
    topo.appendChild(criarMarca());
    topo.appendChild(criarControlesTopo("", true));
    faixa.appendChild(topo);

    var miolo = el("div", "galeria-miolo");
    var left = el("div");
    left.appendChild(el("h1", "", dadosAlbum.titulo));
    left.appendChild(el("p", "galeria-sub", dadosAlbum.autor ? ("Coleção de " + dadosAlbum.autor) : "Álbum online de figurinhas de aves"));
    var pc = el("div", "progresso-compacto");
    var ps = el("span"); ps.appendChild(el("strong", "", String(m.totalEspecies))); ps.appendChild(document.createTextNode(" de " + m.meta + " espécies")); pc.appendChild(ps);
    var tr = el("div", "progresso-linha progresso-mini"); tr.setAttribute("role", "progressbar"); tr.setAttribute("aria-valuenow", String(m.pct)); tr.setAttribute("aria-valuemin", "0"); tr.setAttribute("aria-valuemax", "100");
    var bar = el("div", "progresso-barra"); bar.style.width = m.pct + "%"; if (m.totalEspecies > 0) bar.style.minWidth = "4px"; tr.appendChild(bar); pc.appendChild(tr);
    pc.appendChild(el("span", "progresso-pct", m.pct + "%"));
    pc.appendChild(el("span", "", "Proteção ativa"));
    left.appendChild(pc);
    miolo.appendChild(left);

    var dir = el("div", "galeria-direita");
    var user = listaFotosUsuario();
    if (user.length) {
      var mini = el("figure", "galeria-mini-capa");
      var im = el("img"); im.src = user[0].thumb || user[0].src; im.alt = user[0].comum; mini.appendChild(im);
      dir.appendChild(mini);
    }
    var btnExp = el("button", "btn btn-secundario btn-explorar-galeria");
    btnExp.type = "button";
    btnExp.innerHTML = '<span class="btn-icone">' + IC.lupa + "</span><span>Explorar e buscar</span>";
    btnExp.addEventListener("click", function () { subVisaoExp = "hub"; cardDrill = null; definirVisao("explorar", { forcar: true }); });
    dir.appendChild(btnExp);

    var btnApres = el("button", "btn btn-primario", "Apresentação");
    btnApres.type = "button";
    btnApres.addEventListener("click", function () { abrirApresentacao(0, figurinhas); });
    dir.appendChild(btnApres);
    miolo.appendChild(dir);
    faixa.appendChild(miolo);

    var nav = el("nav", "capitulos");
    nav.id = "filtros-galeria";
    nav.setAttribute("aria-label", "Capítulos do álbum");
    popularChips(nav);
    faixa.appendChild(nav);

    sec.appendChild(faixa);
    return sec;
  }

  /* ==================================================================
     MOTOR DE BUSCA AUTOCOMPLETÁVEL E FILTRAGEM (PÁGINA 2)
     ================================================================== */
  function filtrarLista(lista, flt) {
    if (!flt || flt.tipo === "todas") return lista.slice();
    var espCont = {};
    if (flt.tipo === "varias_fotos") {
      lista.forEach(function (x) {
        if (x.rank === "especie") {
          var k = norm(x.nome_cientifico || x.id);
          espCont[k] = (espCont[k] || 0) + 1;
        }
      });
    }
    return lista.filter(function (f) {
      var c = f.conservacao || {};
      var l = f.local || {};
      var anexos = c.anexos_cites || [];
      switch (flt.tipo) {
        case "especie": return norm(f.nome_cientifico) === norm(flt.valor);
        case "genero": return norm(f.genero) === norm(flt.valor);
        case "familia": return norm(f.familia) === norm(flt.valor);
        case "ordem": return norm(f.ordem) === norm(flt.valor);
        case "bioma": return norm(l.bioma) === norm(flt.valor);
        case "estado": return norm(l.estado) === norm(flt.valor);
        case "municipio": return !l.municipio_ocultado && norm(l.municipio) === norm(flt.valor);
        case "protegidas": return Boolean(l.municipio_ocultado);
        case "ano": return flt.valor === "sem_data" ? !f.data_foto : String(f.data_foto || "").indexOf(flt.valor) === 0;
        case "mes": return String(f.data_foto || "").slice(0, 7) === flt.valor;
        case "estacao": return estacaoSul(String(f.data_foto || "").slice(5, 7)) === flt.valor;
        case "recentes": return Boolean(f.data_foto);
        case "conservacao":
          if (flt.valor === "ameacadas") return Boolean(c.ameacada);
          if (flt.valor === "CR") return c.mma_sigla === "CR" || c.mma_sigla === "CR (PEX)" || c.iucn_sigla === "CR";
          if (flt.valor === "EN") return c.mma_sigla === "EN" || c.iucn_sigla === "EN";
          if (flt.valor === "VU") return c.mma_sigla === "VU" || c.iucn_sigla === "VU";
          if (flt.valor === "NT") return c.iucn_sigla === "NT";
          if (flt.valor === "LC") return c.iucn_sigla === "LC";
          if (flt.valor === "EXT") return ["EW", "EX", "RE"].indexOf(c.mma_sigla) >= 0 || ["EW", "EX"].indexOf(c.iucn_sigla) >= 0;
          if (flt.valor === "CITES-I") return anexos.indexOf("I") >= 0;
          if (flt.valor === "CITES-II") return anexos.indexOf("II") >= 0;
          if (flt.valor === "CITES-III") return anexos.indexOf("III") >= 0;
          if (flt.valor === "sem_aval") return !c.mma_sigla && !c.iucn_sigla && !anexos.length;
          return true;
        case "endemismo":
          if (flt.valor === "endemica") return f.endemismo === "endemica";
          return f.endemismo === flt.valor;
        case "premiadas":
          if (flt.valor === "todas") return ehPremiada(f);
          if (flt.valor === "ameacada") return Boolean(c.ameacada);
          if (flt.valor === "cites") return anexos.indexOf("I") >= 0;
          if (flt.valor === "endemica") return f.endemismo === "endemica";
          if (flt.valor === "favorita") return Boolean(f.favorita);
          return ehPremiada(f);
        case "com_nota": return Boolean(f.nota && String(f.nota).trim());
        case "varias_fotos": return f.rank === "especie" && espCont[norm(f.nome_cientifico || f.id)] > 1;
        case "acima_especie": return f.rank && f.rank !== "especie";
        case "texto": {
          var q = norm(flt.valor);
          if (!q) return true;
          var texto = [
            fmtNumero(f.numero), f.nome_comum, rotuloCientifico(f), f.nome_ingles,
            f.genero, f.familia, f.ordem,
            l.bioma, l.estado, ufDe(l.estado), l.municipio_ocultado ? "local protegido" : l.municipio,
            f.ocorrencia_brasil, c.mma_texto, c.mma_sigla, c.iucn_texto, c.iucn_sigla, c.cites_raw,
            (c.anexos_cites || []).map(function (a) { return "cites anexo " + a; }).join(" "),
            f.favorita ? "favorita premiada" : "",
            ehPremiada(f) ? "premiada especial destaque" : "",
            f.data_foto ? f.data_foto.slice(0, 4) : "sem data",
            q.length >= 3 ? f.nota : ""
          ].join(" ");
          return norm(texto).indexOf(q) >= 0;
        }
        default: return true;
      }
    });
  }

  function construirIndice() {
    var itens = [];
    var vistos = {};
    function add(grupo, chave, label, sub, count, flt, chaves, extra) {
      var id = grupo + ":" + chave;
      if (vistos[id]) return;
      vistos[id] = true;
      itens.push({
        id: id, grupo: grupo, label: label, sub: sub || "", count: count, flt: flt,
        chaves: (chaves || [label]).map(norm).filter(Boolean),
        thumb: extra && extra.thumb || "",
        italico: Boolean(extra && extra.italico),
        especial: Boolean(extra && extra.especial),
        marcarSub: Boolean(extra && extra.marcarSub),
        notas: extra && extra.notas ? norm(extra.notas) : ""
      });
    }

    var porEsp = contarPor(figurinhas, function (f) { return f.nome_cientifico; });
    Object.keys(porEsp).forEach(function (sci) {
      var grp = porEsp[sci];
      var f0 = grp[0];
      var notasTodas = grp.map(function (x) { return x.nota || ""; }).join(" ");
      add(
        "Espécies", sci, f0.nome_comum || rotuloCientifico(f0), rotuloCientifico(f0), grp.length,
        { tipo: "especie", valor: sci, rotulo: f0.nome_comum || rotuloCientifico(f0) },
        [f0.nome_comum || "", rotuloCientifico(f0), f0.nome_ingles || "", fmtNumero(f0.numero)],
        { thumb: f0.thumb || f0.hd, italico: true, especial: ehPremiada(f0), marcarSub: true, notas: notasTodas }
      );
    });

    var porOrd = contarPor(figurinhas, function (f) { return f.ordem; });
    Object.keys(porOrd).sort().forEach(function (v) { add("Taxonomia", "o:" + v, v, "Ordem", porOrd[v].length, { tipo: "ordem", valor: v, rotulo: "Ordem: " + v }, [v]); });
    var porFam = contarPor(figurinhas, function (f) { return f.familia; });
    Object.keys(porFam).sort().forEach(function (v) { add("Taxonomia", "f:" + v, v, "Família", porFam[v].length, { tipo: "familia", valor: v, rotulo: "Família: " + v }, [v]); });
    var porGen = contarPor(figurinhas, function (f) { return f.genero; });
    Object.keys(porGen).sort().forEach(function (v) { add("Taxonomia", "g:" + v, v, "Gênero", porGen[v].length, { tipo: "genero", valor: v, rotulo: "Gênero: " + v }, [v], { italico: true }); });

    var porBio = contarPor(figurinhas, function (f) { return f.local && f.local.bioma; });
    Object.keys(porBio).sort().forEach(function (v) { add("Localização", "b:" + v, v, "Bioma", porBio[v].length, { tipo: "bioma", valor: v, rotulo: "Bioma: " + v }, [v]); });
    var porUF = contarPor(figurinhas, function (f) { return f.local && f.local.estado; });
    Object.keys(porUF).sort().forEach(function (v) {
      var sig = ufDe(v);
      add("Localização", "u:" + v, v + (sig ? " (" + sig + ")" : ""), "Estado", porUF[v].length, { tipo: "estado", valor: v, rotulo: "Estado: " + v }, sig ? [v, sig] : [v]);
    });
    var porMun = contarPor(figurinhas, function (f) { return (f.local && !f.local.municipio_ocultado && f.local.municipio) || ""; });
    Object.keys(porMun).sort().forEach(function (v) {
      var est = porMun[v][0].local.estado || "";
      add("Localização", "m:" + v, v, est ? ("Município · " + est) : "Município", porMun[v].length, { tipo: "municipio", valor: v, rotulo: "Município: " + v }, [v]);
    });
    var nProt = figurinhas.filter(function (f) { return f.local && f.local.municipio_ocultado; }).length;
    if (nProt > 0) add("Localização", "prot", "Locais protegidos (conservação)", "Município e GPS exato ocultados", nProt, { tipo: "protegidas", valor: "1", rotulo: "Local protegido (conservação)" }, ["protegido", "protegidos", "ocultado", "privacidade"]);

    var consDef = [
      ["ameacadas", "Ameaçadas (MMA / IUCN)", "CR, EN ou VU", ["ameacada", "ameacadas", "risco"], { tipo: "conservacao", valor: "ameacadas", rotulo: "Ameaçadas (MMA/IUCN)" }],
      ["CR", "Criticamente em Perigo (CR)", "MMA / IUCN", ["cr", "cr (pex)", "criticamente em perigo", "provavelmente extinta"], { tipo: "conservacao", valor: "CR", rotulo: "Criticamente em Perigo (CR)" }],
      ["EN", "Em Perigo (EN)", "MMA / IUCN", ["en", "em perigo"], { tipo: "conservacao", valor: "EN", rotulo: "Em Perigo (EN)" }],
      ["VU", "Vulnerável (VU)", "MMA / IUCN", ["vu", "vulneravel"], { tipo: "conservacao", valor: "VU", rotulo: "Vulnerável (VU)" }],
      ["CITES-I", "CITES Anexo I", "Comércio internacional estrito", ["cites", "cites i", "anexo i", "anexo 1"], { tipo: "conservacao", valor: "CITES-I", rotulo: "CITES Anexo I" }],
      ["CITES-II", "CITES Anexo II", "Comércio controlado", ["cites ii", "anexo ii", "anexo 2"], { tipo: "conservacao", valor: "CITES-II", rotulo: "CITES Anexo II" }],
      ["CITES-III", "CITES Anexo III", "Proteção nacional declarada", ["cites iii", "anexo iii", "anexo 3"], { tipo: "conservacao", valor: "CITES-III", rotulo: "CITES Anexo III" }],
      ["NT", "Quase Ameaçada (NT)", "Lista global IUCN", ["nt", "quase ameacada"], { tipo: "conservacao", valor: "NT", rotulo: "Quase Ameaçada (NT)" }],
      ["LC", "Pouco Preocupante (LC)", "Lista global IUCN", ["lc", "pouco preocupante"], { tipo: "conservacao", valor: "LC", rotulo: "Pouco Preocupante (LC)" }],
      ["EXT", "Extinta / Regionalmente extinta", "EW, EX ou RE", ["ew", "ex", "re", "extinta"], { tipo: "conservacao", valor: "EXT", rotulo: "Extinta (EW/EX/RE)" }],
      ["endemica", "Endêmicas do Brasil", "Só ocorrem no país", ["endemica", "endemicas", "endemico", "endemismo", "so do brasil"], { tipo: "endemismo", valor: "endemica", rotulo: "Endêmicas do Brasil" }],
      ["premiadas", "Figurinhas premiadas", "Especiais, endêmicas e favoritas", ["premiada", "premiadas", "especial", "especiais", "favorita", "destaque"], { tipo: "premiadas", valor: "todas", rotulo: "Figurinhas premiadas" }]
    ];
    consDef.forEach(function (t) {
      var cnt = filtrarLista(figurinhas, t[4]).length;
      if (cnt > 0) add("Conservação e destaques", t[0], t[1], t[2], cnt, t[4], t[3], { especial: t[0] === "premiadas" || t[0] === "endemica" || t[0] === "ameacadas" });
    });

    var porAno = contarPor(figurinhas, function (f) { return f.data_foto ? String(f.data_foto).slice(0, 4) : "sem_data"; });
    Object.keys(porAno).sort().reverse().forEach(function (a) {
      add("Data", "ano:" + a, a === "sem_data" ? "Sem data registrada" : a, "Ano do registro", porAno[a].length, { tipo: "ano", valor: a, rotulo: a === "sem_data" ? "Sem data" : "Ano: " + a }, [a === "sem_data" ? "sem data" : a]);
    });
    return itens;
  }

  function scoreItem(it, q) {
    var best = 99;
    it.chaves.forEach(function (c) {
      if (c === q) best = Math.min(best, 0);
      else if (c.indexOf(q) === 0) best = Math.min(best, 1);
      else if ((" " + c).indexOf(" " + q) >= 0) best = Math.min(best, 2);
      else if (c.indexOf(q) >= 0) best = Math.min(best, 3);
    });
    if (best === 99 && q.length >= 3 && it.notas && (" " + it.notas).indexOf(" " + q) >= 0) best = 4;
    return best;
  }

  function buscarAc(q) {
    var nq = norm(q);
    if (!nq) return [];
    var hits = [];
    indiceBusca.forEach(function (it) {
      var s = scoreItem(it, nq);
      if (s < 99) hits.push({ it: it, s: s });
    });
    hits.sort(function (a, b) {
      if (a.s !== b.s) return a.s - b.s;
      return b.it.count - a.it.count;
    });
    var top = hits.slice(0, 8);
    // Ordena grupos pelo melhor score encontrado dentro de cada grupo
    var melhorPorGrupo = {};
    var mapaGrupos = {};
    top.forEach(function (h) {
      var g = h.it.grupo;
      if (melhorPorGrupo[g] === undefined || h.s < melhorPorGrupo[g]) melhorPorGrupo[g] = h.s;
      if (!mapaGrupos[g]) mapaGrupos[g] = [];
      mapaGrupos[g].push(h.it);
    });
    return Object.keys(mapaGrupos).sort(function (a, b) { return melhorPorGrupo[a] - melhorPorGrupo[b]; }).map(function (g) {
      return { grupo: g, itens: mapaGrupos[g] };
    });
  }

  /* ==================================================================
     MAPA VETORIAL OFFLINE DO BRASIL (/assets/mapa_brasil.json)
     ================================================================== */
  function carregarMapaBrasil() {
    if (mapaBrasil) return Promise.resolve(mapaBrasil);
    if (mapaPromise) return mapaPromise;
    mapaPromise = fetch("assets/mapa_brasil.json")
      .then(function (r) { return r.json(); })
      .then(function (d) { mapaBrasil = d; return d; })
      .catch(function () { return null; });
    return mapaPromise;
  }

  function projBrasil(lon, lat, b) {
    var x = (lon - b.lon_min) / (b.lon_max - b.lon_min) * b.width;
    var y = (b.lat_max - lat) / (b.lat_max - b.lat_min) * b.height;
    return [x, y];
  }

  function renderAbaMapa(container) {
    container.innerHTML = '<p class="detalhes">Carregando mapa dos biomas do Brasil...</p>';
    carregarMapaBrasil().then(function (dados) {
      if (!dados || !Array.isArray(dados.biomas)) {
        container.innerHTML = '<p class="detalhes">Mapa indisponível offline.</p>';
        return;
      }
      var b = dados.bounds;
      var porBioma = contarPor(figurinhas, function (f) { return f.local && f.local.bioma; });
      var pontos = figurinhas.filter(function (f) {
        var l = f.local || {};
        return (typeof l.latitude === "number" && typeof l.longitude === "number") || (typeof l.lat_aprox === "number" && typeof l.lon_aprox === "number");
      });

      var layout = el("div", "mapa-layout");
      var cartao = el("div", "mapa-cartao");
      var svgWrap = el("div", "mapa-svg-wrap");
      var ns = "http://www.w3.org/2000/svg";
      var svg = document.createElementNS(ns, "svg");
      svg.setAttribute("viewBox", "0 0 " + b.width + " " + b.height);
      svg.setAttribute("class", "mapa-svg");
      svg.setAttribute("role", "img");
      svg.setAttribute("aria-label", "Mapa dos 6 biomas do Brasil com a localização das fotografias");

      dados.biomas.forEach(function (bio) {
        var cnt = porBioma[bio.nome] ? porBioma[bio.nome].length : 0;
        var path = document.createElementNS(ns, "path");
        path.setAttribute("d", bio.d);
        path.setAttribute("class", "bioma-path" + (cnt > 0 ? " com-registro" : ""));
        path.setAttribute("tabindex", "0");
        path.setAttribute("role", "button");
        path.setAttribute("aria-label", bio.nome + ": " + plural(cnt, "figurinha", "figurinhas"));
        var title = document.createElementNS(ns, "title");
        title.textContent = bio.nome + " (" + plural(cnt, "figurinha", "figurinhas") + ")";
        path.appendChild(title);
        if (cnt > 0) {
          var ir = function () { abrirGradeComFiltro({ tipo: "bioma", valor: bio.nome, rotulo: "Bioma: " + bio.nome, origemCard: "localizacao" }); };
          path.addEventListener("click", ir);
          path.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); ir(); } });
        }
        svg.appendChild(path);
      });

      dados.biomas.forEach(function (bio) {
        var txt = document.createElementNS(ns, "text");
        txt.setAttribute("x", String(bio.label_x));
        txt.setAttribute("y", String(bio.label_y));
        txt.setAttribute("class", "bioma-label");
        txt.textContent = bio.nome === "Mata Atlântica" ? "M. Atlântica" : bio.nome;
        svg.appendChild(txt);
      });

      var lado = el("div", "mapa-lado");
      var previa = el("div", "mapa-previa");
      function atualizarPrevia(f) {
        pontoMapaSel = f ? f.id : null;
        previa.innerHTML = "";
        if (!f) {
          previa.appendChild(el("h3", "", "Selecione um ponto no mapa"));
          previa.appendChild(el("p", "", pontos.length ? (plural(pontos.length, "registro georreferenciado", "registros georreferenciados") + ". Clique em um pino ou bioma para explorar.") : "Publique fotos com GPS para ver os pinos neste mapa."));
          return;
        }
        var l = f.local || {};
        var im = el("img", "mapa-previa-foto");
        im.src = f.thumb || f.hd;
        im.alt = f.nome_comum || f.nome_cientifico || "Ave";
        previa.appendChild(im);
        previa.appendChild(el("h3", "", fmtNumero(f.numero) + " · " + (f.nome_comum || f.nome_cientifico || "Espécie")));
        previa.appendChild(el("p", "", fmtLocal(l) + (l.gps_ocultado ? " (área aproximada ~20 km)" : " (GPS exato)")));
        var ac = el("div", "acoes");
        var bVer = el("button", "btn btn-primario btn-compacto", "Abrir figurinha");
        bVer.type = "button";
        bVer.addEventListener("click", function () { abrirModalLista([f], 0); });
        ac.appendChild(bVer);
        if (l.precisao_gps === "exata" && typeof l.latitude === "number" && typeof l.longitude === "number") {
          var aOsm = el("a", "modal-mapa-link", "OpenStreetMap ↗");
          aOsm.href = "https://www.openstreetmap.org/?mlat=" + l.latitude + "&mlon=" + l.longitude + "#map=13/" + l.latitude + "/" + l.longitude;
          aOsm.target = "_blank";
          aOsm.rel = "noopener noreferrer";
          ac.appendChild(aOsm);
        }
        previa.appendChild(ac);
        var btns = lado.querySelectorAll(".mapa-ponto-btn");
        for (var i = 0; i < btns.length; i++) btns[i].classList.toggle("ativo", btns[i].getAttribute("data-pid") === f.id);
      }

      var pontosOrdenadosSvg = pontos.slice().sort(function (a, b) {
        var pa = Boolean(a.local && a.local.gps_ocultado) ? 0 : 1;
        var pb = Boolean(b.local && b.local.gps_ocultado) ? 0 : 1;
        return pa - pb;
      });
      pontosOrdenadosSvg.forEach(function (f) {
        var l = f.local || {};
        var prot = Boolean(l.gps_ocultado);
        var lat = prot ? l.lat_aprox : l.latitude;
        var lon = prot ? l.lon_aprox : l.longitude;
        var xy = projBrasil(lon, lat, b);
        var shape = document.createElementNS(ns, "circle");
        shape.setAttribute("cx", xy[0].toFixed(1));
        shape.setAttribute("cy", xy[1].toFixed(1));
        shape.setAttribute("r", prot ? "14" : "6.5");
        shape.setAttribute("class", prot ? "mapa-circulo-aprox" : "mapa-pino-exato");
        shape.setAttribute("tabindex", "0");
        shape.setAttribute("role", "button");
        shape.setAttribute("aria-label", (f.nome_comum || f.nome_cientifico) + (prot ? " (área aproximada protegida)" : " (ponto exato)"));
        var tt = document.createElementNS(ns, "title");
        tt.textContent = (f.nome_comum || f.nome_cientifico) + " — " + (prot ? "Área protegida (~20 km)" : fmtLocal(l));
        shape.appendChild(tt);
        shape.addEventListener("click", function () { atualizarPrevia(f); });
        shape.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); atualizarPrevia(f); } });
        svg.appendChild(shape);
      });

      svgWrap.appendChild(svg);
      cartao.appendChild(svgWrap);
      var leg = el("div", "mapa-legenda");
      var li1 = el("span", "legenda-item"); li1.innerHTML = '<span class="leg-dot"></span> Localização exata'; leg.appendChild(li1);
      var li2 = el("span", "legenda-item"); li2.innerHTML = '<span class="leg-ring"></span> Espécie protegida (área ~20 km)'; leg.appendChild(li2);
      var li3 = el("span", "legenda-item", "Clique em um bioma para filtrar"); leg.appendChild(li3);
      cartao.appendChild(leg);

      lado.appendChild(previa);
      if (pontos.length) {
        var listaP = el("div", "mapa-lista-pontos");
        pontos.forEach(function (f) {
          var prot = Boolean(f.local && f.local.gps_ocultado);
          var btn = el("button", "mapa-ponto-btn" + (prot ? " protegido" : ""));
          btn.type = "button";
          btn.setAttribute("data-pid", f.id);
          var esq = el("span");
          esq.appendChild(el("strong", "", f.nome_comum || f.nome_cientifico || "Ave"));
          esq.appendChild(document.createTextNode(" · " + (prot ? "Protegido" : (f.local.municipio || f.local.estado || ""))));
          btn.appendChild(esq);
          btn.appendChild(el("span", "drill-count", fmtNumero(f.numero)));
          btn.addEventListener("click", function () { atualizarPrevia(f); });
          listaP.appendChild(btn);
        });
        lado.appendChild(listaP);
      }
      var selIni = pontos.find(function (p) { return p.id === pontoMapaSel; }) || pontos[0] || null;
      atualizarPrevia(selIni);

      layout.appendChild(cartao);
      layout.appendChild(lado);
      container.innerHTML = "";
      container.appendChild(layout);
    });
  }

  /* ==================================================================
     RENDERIZAÇÃO DA SEGUNDA PÁGINA (EXPLORAR ÁLBUM)
     ================================================================== */
  function criarHeaderExplorar() {
    var topo = el("header", "exp-topo");
    topo.appendChild(criarMarca());
    var dir = el("div", "topo-controles");
    var bCapa = el("button", "btn btn-fantasma btn-voltar-capa-exp", "← Capa");
    bCapa.type = "button";
    bCapa.addEventListener("click", function () { definirVisao("capa"); });
    dir.appendChild(bCapa);

    var bApres = el("button", "btn btn-fantasma btn-apres-exp", "Apresentação");
    bApres.type = "button";
    bApres.addEventListener("click", function () { abrirApresentacao(0, figurinhas); });
    dir.appendChild(bApres);

    dir.appendChild(criarControlesTopo("", false, "Estilo"));
    topo.appendChild(dir);
    return topo;
  }

  function executarFiltroAc(flt) {
    if (flt && flt.tipo === "familia" && flt.valor) {
      abrirPaginaFamilia(flt.valor);
      return;
    }
    abrirGradeComFiltro(flt);
  }

  function abrirGradeComFiltro(flt) {
    filtroExplorar = flt;
    filtroChipGaleria = "todas";
    termoGrade = "";
    if (campoBuscaGrade) campoBuscaGrade.value = "";
    definirVisao("grade");
  }

  function criarSecaoBusca() {
    var sec = el("section", "busca-secao");
    sec.setAttribute("aria-label", "Pesquisa no álbum");

    var combobox = el("div", "combobox-wrap");
    var box = el("div", "busca-campo-box");
    var lupa = el("span", "busca-lupa"); lupa.innerHTML = IC.lupa; box.appendChild(lupa);

    var inp = el("input", "busca-input");
    inp.id = "exp-busca";
    inp.type = "search";
    inp.autocomplete = "off";
    inp.spellcheck = false;
    inp.value = termoExp;
    inp.setAttribute("role", "combobox");
    inp.setAttribute("aria-autocomplete", "list");
    inp.setAttribute("aria-expanded", "false");
    inp.setAttribute("aria-controls", "exp-ac");
    inp.setAttribute("aria-label", "Buscar espécie, gênero, família, município, bioma ou status de conservação");
    inp.placeholder = window.innerWidth <= 520 ? "Buscar espécie, família ou local..." : "Buscar espécie, gênero, família, município, UF, bioma ou conservação...";
    box.appendChild(inp);

    var atalho = el("span", "busca-atalho", "/");
    atalho.setAttribute("aria-hidden", "true");
    atalho.hidden = Boolean(termoExp.trim());
    box.appendChild(atalho);

    var limpar = el("button", "busca-limpar", "✕");
    limpar.type = "button";
    limpar.setAttribute("aria-label", "Limpar busca");
    limpar.hidden = !termoExp.trim();
    box.appendChild(limpar);
    combobox.appendChild(box);

    var painel = el("div", "autocomplete-painel");
    painel.id = "exp-ac";
    painel.setAttribute("role", "listbox");
    painel.setAttribute("aria-label", "Sugestões de busca");
    painel.hidden = true;
    combobox.appendChild(painel);
    sec.appendChild(combobox);

    function fecharAc() {
      painel.hidden = true;
      inp.setAttribute("aria-expanded", "false");
      inp.removeAttribute("aria-activedescendant");
      acAtivo = -1;
    }

    function destacarIdx(novo) {
      if (!acItens.length) return;
      acAtivo = (novo + acItens.length) % acItens.length;
      var opts = painel.querySelectorAll("[data-ac-i]");
      for (var i = 0; i < opts.length; i++) {
        var at = i === acAtivo;
        opts[i].setAttribute("aria-selected", at ? "true" : "false");
        if (at) {
          inp.setAttribute("aria-activedescendant", opts[i].id);
          opts[i].scrollIntoView({ block: "nearest" });
        }
      }
    }

    function atualizarAc(forcar) {
      termoExp = inp.value || "";
      var tem = termoExp.trim().length > 0;
      limpar.hidden = !tem;
      atalho.hidden = tem;
      if (!tem && !forcar) { fecharAc(); return; }

      var grupos = buscarAc(termoExp);
      var flat = [];
      painel.innerHTML = "";
      if (!grupos.length) {
        var vz = el("div", "ac-vazio");
        vz.appendChild(el("span", "", "Nenhuma sugestão para “" + termoExp.trim() + "”. Tente espécie, UF (PR, SC), bioma ou sigla (CR, EN, VU)."));
        var vac = el("div", "ac-vazio-acoes");
        [
          ["Limpar busca", function () { inp.value = ""; atualizarAc(false); inp.focus(); }],
          ["Endêmicas", function () { abrirGradeComFiltro({ tipo: "endemismo", valor: "endemica", rotulo: "Endêmicas do Brasil" }); }],
          ["Ameaçadas", function () { abrirGradeComFiltro({ tipo: "conservacao", valor: "ameacadas", rotulo: "Ameaçadas (MMA / IUCN)" }); }],
          ["Ver mapa", function () { subVisaoExp = "drill"; cardDrill = "localizacao"; abaDrill = "mapa"; fecharAc(); renderExplorar(); }]
        ].forEach(function (a) {
          var b = el("button", "chip", a[0]); b.type = "button"; b.addEventListener("click", a[1]); vac.appendChild(b);
        });
        vz.appendChild(vac);
        painel.appendChild(vz);
        anunciar("Nenhuma sugestão encontrada.");
      } else {
        grupos.forEach(function (g) {
          var gd = el("div", "ac-grupo");
          gd.setAttribute("role", "group");
          gd.setAttribute("aria-label", g.grupo);
          gd.appendChild(el("div", "ac-grupo-titulo", g.grupo));
          g.itens.forEach(function (it) {
            var idx = flat.length;
            flat.push(it);
            var opt = el("div", "ac-item");
            opt.id = "exp-opt-" + idx;
            opt.setAttribute("role", "option");
            opt.setAttribute("tabindex", "-1");
            opt.setAttribute("aria-selected", "false");
            opt.setAttribute("data-ac-i", String(idx));

            var esq = el("span", "ac-item-esq");
            if (it.thumb) {
              var im = el("img", "ac-thumb"); im.src = it.thumb; im.alt = ""; im.loading = "lazy"; im.decoding = "async"; esq.appendChild(im);
            } else {
              var ic = el("span", "ac-icone" + (it.especial ? " especial" : ""));
              ic.innerHTML = it.grupo === "Data" ? IC.cal : (it.grupo === "Localização" ? IC.loc : (it.grupo === "Taxonomia" ? IC.arv : IC.esc));
              esq.appendChild(ic);
            }
            var tx = el("span", "ac-texto");
            var lb = el("span", "ac-label" + (it.italico && it.grupo === "Taxonomia" ? " italico" : ""));
            lb.innerHTML = destacar(it.label, termoExp);
            var sb = el("span", "ac-sub" + (it.italico && it.grupo === "Espécies" ? " italico" : ""));
            if (it.marcarSub) sb.innerHTML = destacar(it.sub, termoExp);
            else sb.textContent = it.sub;
            tx.appendChild(lb); tx.appendChild(sb);
            esq.appendChild(tx);
            opt.appendChild(esq);
            opt.appendChild(el("span", "ac-count", plural(it.count, "fig.", "figs.")));
            opt.addEventListener("click", function () { fecharAc(); executarFiltroAc(it.flt); });
            gd.appendChild(opt);
          });
          painel.appendChild(gd);
        });
        var nTotal = filtrarLista(figurinhas, { tipo: "texto", valor: termoExp }).length;
        var rod = el("div", "ac-rodape");
        var idxAll = flat.length;
        flat.push({ flt: { tipo: "texto", valor: termoExp.trim(), rotulo: 'Busca: "' + termoExp.trim() + '"' } });
        var bAll = el("div", "ac-ver-todos", "Ver todos os resultados para “" + termoExp.trim() + "” (" + nTotal + ")");
        bAll.id = "exp-opt-" + idxAll;
        bAll.setAttribute("role", "option");
        bAll.setAttribute("tabindex", "-1");
        bAll.setAttribute("aria-selected", "false");
        bAll.setAttribute("data-ac-i", String(idxAll));
        bAll.addEventListener("click", function () { fecharAc(); abrirGradeComFiltro({ tipo: "texto", valor: termoExp.trim(), rotulo: 'Busca: "' + termoExp.trim() + '"' }); });
        rod.appendChild(bAll);
        painel.appendChild(rod);
        anunciar(plural(flat.length - 1, "sugestão encontrada", "sugestões encontradas") + ".");
      }
      acItens = flat;
      acAtivo = -1;
      painel.hidden = false;
      inp.setAttribute("aria-expanded", "true");
      inp.removeAttribute("aria-activedescendant");
    }

    inp.addEventListener("input", function () {
      if (timerDebounce) clearTimeout(timerDebounce);
      timerDebounce = setTimeout(function () { atualizarAc(false); }, 110);
    });
    inp.addEventListener("keydown", function (ev) {
      if (ev.key === "ArrowDown") {
        ev.preventDefault();
        if (painel.hidden && inp.value.trim()) atualizarAc(true);
        else destacarIdx(acAtivo + 1);
      } else if (ev.key === "ArrowUp") {
        ev.preventDefault();
        if (painel.hidden && inp.value.trim()) atualizarAc(true);
        else destacarIdx(acAtivo - 1);
      } else if (ev.key === "Enter") {
        if (!painel.hidden && acAtivo >= 0 && acItens[acAtivo]) {
          ev.preventDefault();
          var esc = acItens[acAtivo];
          fecharAc();
          executarFiltroAc(esc.flt);
        } else if (inp.value.trim()) {
          ev.preventDefault();
          fecharAc();
          abrirGradeComFiltro({ tipo: "texto", valor: inp.value.trim(), rotulo: 'Busca: "' + inp.value.trim() + '"' });
        }
      } else if (ev.key === "Escape") {
        if (!painel.hidden) { ev.preventDefault(); fecharAc(); }
        else if (inp.value) { ev.preventDefault(); inp.value = ""; atualizarAc(false); }
      }
    });
    limpar.addEventListener("click", function () { inp.value = ""; atualizarAc(false); inp.focus(); });
    document.addEventListener("click", function (ev) {
      if (!painel.hidden && !combobox.contains(ev.target)) fecharAc();
    });

    // Atalhos rápidos dinâmicos (sempre refletem os dados reais do álbum)
    var m = calcularMetricas();
    var atalhos = [];
    if (m.totalEspeciais > 0) atalhos.push(["Premiadas", m.totalEspeciais, { tipo: "premiadas", valor: "todas", rotulo: "Figurinhas premiadas" }, true]);
    if (m.totalEndemicas > 0) atalhos.push(["Endêmicas do Brasil", m.totalEndemicas, { tipo: "endemismo", valor: "endemica", rotulo: "Endêmicas do Brasil" }, false]);
    if (m.totalAmeacadas > 0) atalhos.push(["Ameaçadas", filtrarLista(figurinhas, { tipo: "conservacao", valor: "ameacadas" }).length, { tipo: "conservacao", valor: "ameacadas", rotulo: "Ameaçadas (MMA / IUCN)" }, false]);
    if (m.totalCitesI > 0) atalhos.push(["CITES I", filtrarLista(figurinhas, { tipo: "conservacao", valor: "CITES-I" }).length, { tipo: "conservacao", valor: "CITES-I", rotulo: "CITES Anexo I" }, false]);
    var porBio = contarPor(figurinhas, function (f) { return f.local && f.local.bioma; });
    var bioTop = Object.keys(porBio).sort(function (a, b) { return porBio[b].length - porBio[a].length; })[0];
    if (bioTop) atalhos.push([bioTop, porBio[bioTop].length, { tipo: "bioma", valor: bioTop, rotulo: "Bioma: " + bioTop }, false]);
    var porAno = contarPor(figurinhas, function (f) { return f.data_foto ? String(f.data_foto).slice(0, 4) : ""; });
    var anoTop = Object.keys(porAno).sort().reverse()[0];
    if (anoTop) atalhos.push([anoTop, porAno[anoTop].length, { tipo: "ano", valor: anoTop, rotulo: "Ano: " + anoTop }, false]);

    if (atalhos.length) {
      var faixa = el("div", "atalhos-rapidos");
      faixa.setAttribute("role", "group");
      faixa.setAttribute("aria-label", "Atalhos rápidos");
      faixa.appendChild(el("span", "atalhos-label", "Acesso rápido:"));
      atalhos.forEach(function (a) {
        var b = el("button", "chip" + (a[3] ? " especial" : ""));
        b.type = "button";
        b.appendChild(document.createTextNode(a[0] + " "));
        b.appendChild(el("span", "chip-n", String(a[1])));
        b.addEventListener("click", function () { abrirGradeComFiltro(a[2]); });
        faixa.appendChild(b);
      });
      sec.appendChild(faixa);
    }
    return sec;
  }

  function thumbsDisjuntas(candidatas, usadasGlobal, max) {
    var out = [];
    for (var i = 0; i < candidatas.length && out.length < max; i++) {
      var f = candidatas[i];
      var src = f.thumb || f.hd;
      if (src && !usadasGlobal[src]) {
        usadasGlobal[src] = true;
        out.push(src);
      }
    }
    return out;
  }

  function renderHubCards(m) {
    var usadasGlobal = {};
    var recentes = figurinhas.filter(function (f) { return Boolean(f.data_foto); }).sort(function (a, b) { return String(b.data_foto).localeCompare(String(a.data_foto)); });
    var comLocal = figurinhas.filter(function (f) { return f.local && f.local.bioma; });
    var comCons = filtrarLista(figurinhas, { tipo: "conservacao", valor: "ameacadas" });
    var comPrem = figurinhas.filter(ehPremiada);
    var comNota = figurinhas.filter(function (f) { return f.nota && String(f.nota).trim(); });

    var cards = [
      {
        id: "data", titulo: "Data", dica: "Quando foram fotografadas", icone: IC.cal, destaque: false,
        metrica: m.faixaAnos,
        sub: plural(m.totalAnos, "ano", "anos") + " · " + plural(m.totalMeses, "mês", "meses") + (m.semData ? " · " + m.semData + " sem data" : ""),
        thumbs: thumbsDisjuntas(recentes, usadasGlobal, 3)
      },
      {
        id: "localizacao", titulo: "Localização geográfica", dica: "Mapa, biomas, estados e cidades", icone: IC.loc, destaque: false,
        metrica: plural(m.totalBiomas, "bioma", "biomas") + " · " + plural(m.totalEstados, "estado", "estados"),
        sub: plural(m.totalMunicipios, "município público", "municípios públicos") + (m.totalProtegidas ? " · " + plural(m.totalProtegidas, "local protegido", "locais protegidos") : ""),
        thumbs: thumbsDisjuntas(comLocal, usadasGlobal, 3)
      },
      {
        id: "taxonomia", titulo: "Taxonomia", dica: "Parentesco das aves", icone: IC.arv, destaque: false,
        metrica: plural(m.totalOrdens, "ordem", "ordens") + " · " + plural(m.totalFamilias, "família", "famílias"),
        sub: plural(m.totalGeneros, "gênero", "gêneros") + " · " + plural(m.totalEspecies, "espécie", "espécies") + (m.acimaEspecie ? " + " + m.acimaEspecie + " acima" : ""),
        thumbs: thumbsDisjuntas(figurinhas, usadasGlobal, 3)
      },
      {
        id: "conservacao", titulo: "Status de conservação", dica: "Risco oficial e comércio", icone: IC.esc, destaque: false,
        metrica: plural(m.totalAmeacadas, "espécie ameaçada", "espécies ameaçadas") + (m.totalCitesI ? " · " + m.totalCitesI + " CITES I" : ""),
        sub: "Portaria MMA 148/2022, IUCN e CITES",
        thumbs: thumbsDisjuntas(comCons.concat(figurinhas), usadasGlobal, 3)
      },
      {
        id: "premiadas", titulo: "Figurinhas premiadas", dica: "Especiais, só do Brasil e favoritas", icone: IC.est, destaque: true,
        metrica: plural(m.totalEspeciais, "premiada", "premiadas"),
        sub: m.totalEndemicas + " endêmicas · " + m.totalAmeacadas + " ameaçadas · " + m.totalFavoritas + " favoritas",
        thumbs: thumbsDisjuntas(comPrem.concat(figurinhas), usadasGlobal, 3)
      },
      {
        id: "colecao", titulo: "Coleção e notas", dica: "Mais jeitos de explorar", icone: IC.cam, destaque: false,
        metrica: plural(m.comNota, "nota de campo", "notas de campo"),
        sub: "Notas · Várias fotos · Acima de espécie · Sem data",
        thumbs: thumbsDisjuntas(comNota.concat(figurinhas), usadasGlobal, 3)
      }
    ];

    var grid = el("div", "cards-grade");
    cards.forEach(function (c) {
      var btn = el("button", "cat-card" + (c.destaque ? " destaque" : ""));
      btn.type = "button";
      btn.setAttribute("data-card-id", c.id);

      var topo = el("div", "cat-card-topo");
      var inline = el("div", "cat-cabeca-inline");
      var iw = el("span", "cat-icone-wrap"); iw.innerHTML = c.icone; inline.appendChild(iw);
      var cp = el("div", "cat-card-corpo");
      cp.appendChild(el("span", "cat-titulo", c.titulo));
      cp.appendChild(el("span", "cat-dica", c.dica));
      inline.appendChild(cp);
      topo.appendChild(inline);
      topo.appendChild(el("span", "cat-seta", "→"));
      btn.appendChild(topo);

      if (modoCards === "p2" && c.thumbs.length > 0) {
        var tw = el("div", "cat-thumbs");
        tw.setAttribute("aria-hidden", "true");
        c.thumbs.forEach(function (src) {
          var td = el("div", "cat-thumb");
          var im = el("img"); im.src = src; im.alt = ""; im.loading = "lazy"; im.decoding = "async"; td.appendChild(im);
          tw.appendChild(td);
        });
        btn.appendChild(tw);
      }

      var rod = el("div", "cat-card-rodape");
      rod.appendChild(el("span", "cat-metrica", c.metrica));
      rod.appendChild(el("span", "cat-subtitulo", c.sub));
      btn.appendChild(rod);

      btn.addEventListener("click", function () {
        if (c.id === "taxonomia") {
          definirVisao("taxonomia");
          return;
        }
        subVisaoExp = "drill";
        cardDrill = c.id;
        abaDrill = null;
        filtroDrill = "";
        renderExplorar();
        var h = explorarEl.querySelector("h1");
        if (h && h.focus) h.focus();
      });
      btn.addEventListener("keydown", function (ev) {
        var all = Array.prototype.slice.call(grid.querySelectorAll(".cat-card"));
        var idx = all.indexOf(btn);
        var cols = window.innerWidth <= 680 ? 1 : (window.innerWidth <= 980 ? 2 : 3);
        var alvo = -1;
        if (ev.key === "ArrowRight") alvo = Math.min(all.length - 1, idx + 1);
        else if (ev.key === "ArrowLeft") alvo = Math.max(0, idx - 1);
        else if (ev.key === "ArrowDown") alvo = Math.min(all.length - 1, idx + cols);
        else if (ev.key === "ArrowUp") alvo = Math.max(0, idx - cols);
        if (alvo >= 0 && alvo !== idx) { ev.preventDefault(); all[alvo].focus(); }
      });
      grid.appendChild(btn);
    });
    return grid;
  }

  function dadosDrilldown(id) {
    var m = calcularMetricas();
    function porMapa(mapa, tipo, subFn, italico) {
      return Object.keys(mapa).map(function (k) {
        var grp = mapa[k];
        return {
          label: k, sub: subFn ? subFn(k, grp) : "", count: grp.length,
          thumb: grp[0] ? (grp[0].thumb || grp[0].hd) : "", italico: Boolean(italico),
          flt: { tipo: tipo, valor: k, rotulo: k, origemCard: id }
        };
      }).sort(function (a, b) { return b.count - a.count || a.label.localeCompare(b.label); });
    }

    if (id === "data") {
      var anos = contarPor(figurinhas, function (f) { return f.data_foto ? String(f.data_foto).slice(0, 4) : "sem_data"; });
      var meses = contarPor(figurinhas, function (f) { return f.data_foto ? String(f.data_foto).slice(0, 7) : ""; });
      var ests = contarPor(figurinhas, function (f) { return estacaoSul(String(f.data_foto || "").slice(5, 7)); });
      return {
        titulo: "Data", desc: "Linha do tempo dos seus registros em campo.",
        abas: [
          { id: "anos", label: "Por ano", itens: Object.keys(anos).sort().reverse().map(function (a) { return { label: a === "sem_data" ? "Sem data registrada" : a, sub: a === "sem_data" ? "EXIF sem data" : "Registros no ano", count: anos[a].length, thumb: anos[a][0].thumb, flt: { tipo: "ano", valor: a, rotulo: a === "sem_data" ? "Sem data" : "Ano: " + a, origemCard: id } }; }) },
          { id: "meses", label: "Por mês", itens: Object.keys(meses).sort().reverse().map(function (ms) { var p = ms.split("-"); var rot = MESES_LONGOS[parseInt(p[1], 10) - 1] + "/" + p[0]; return { label: rot, sub: "Mês da foto", count: meses[ms].length, thumb: meses[ms][0].thumb, flt: { tipo: "mes", valor: ms, rotulo: rot, origemCard: id } }; }) },
          { id: "estacoes", label: "Por estação", itens: ["Verão", "Outono", "Inverno", "Primavera", "Sem data"].filter(function (e) { return ests[e]; }).map(function (e) { return { label: e, sub: e === "Sem data" ? "EXIF sem data" : "Hemisfério Sul", count: ests[e].length, thumb: ests[e][0].thumb, flt: { tipo: e === "Sem data" ? "ano" : "estacao", valor: e === "Sem data" ? "sem_data" : e, rotulo: e === "Sem data" ? "Sem data" : "Estação: " + e, origemCard: id } }; }) }
        ]
      };
    }

    if (id === "localizacao") {
      var porBio = contarPor(figurinhas, function (f) { return f.local && f.local.bioma; });
      var porUF = contarPor(figurinhas, function (f) { return f.local && f.local.estado; });
      var porMun = contarPor(figurinhas, function (f) { return (f.local && !f.local.municipio_ocultado && f.local.municipio) || ""; });
      var itensUF = porMapa(porUF, "estado", function (_k, grp) {
        var bs = {};
        grp.forEach(function (x) { if (x.local && x.local.bioma) bs[x.local.bioma] = true; });
        return Object.keys(bs).sort().join(", ");
      });
      var extrasLoc = [];
      if (m.totalProtegidas > 0) {
        extrasLoc.push({ label: "Locais protegidos (conservação)", sub: "Município e GPS exato ocultados", count: m.totalProtegidas, especial: true, flt: { tipo: "protegidas", valor: "1", rotulo: "Local protegido (conservação)", origemCard: id } });
      }
      return {
        titulo: "Localização geográfica", desc: "Explore pelo mapa dos biomas do Brasil, estados ou municípios públicos. Espécies protegidas exibem apenas área aproximada (~20 km).",
        abas: [
          { id: "mapa", label: "Mapa", mapa: true, itens: [] },
          { id: "biomas", label: "Biomas (" + (m.totalBiomas + m.totalAreasExtras) + ")", itens: porMapa(porBio, "bioma", function (_k, grp) { var ta = grp[0].local.tipo_area; return ta === "zona_costeira_marinha" ? "Área costeira e marinha" : (ta === "agua_continental" ? "Águas continentais" : plural(contarEspeciesUnicas(grp), "espécie", "espécies")); }) },
          { id: "estados", label: "Estados (" + m.totalEstados + ")", itens: itensUF },
          { id: "municipios", label: "Municípios públicos (" + m.totalMunicipios + ")", itens: porMapa(porMun, "municipio", function (_k, grp) { return (grp[0].local.estado || "") + (grp[0].local.bioma ? " · " + grp[0].local.bioma : ""); }), extras: extrasLoc }
        ]
      };
    }

    if (id === "taxonomia") {
      return {
        titulo: "Taxonomia", desc: "Hierarquia taxonômica das aves do álbum (base eBird/Clements + Portaria MMA 148/2022).",
        abas: [
          { id: "ordens", label: "Ordens (" + m.totalOrdens + ")", itens: porMapa(contarPor(figurinhas, function (f) { return f.ordem; }), "ordem", function (_k, grp) { return plural(contarEspeciesUnicas(grp), "espécie", "espécies"); }) },
          { id: "familias", label: "Famílias (" + m.totalFamilias + ")", itens: porMapa(contarPor(figurinhas, function (f) { return f.familia; }), "familia", function (_k, grp) { return grp[0].ordem || "Família"; }) },
          { id: "generos", label: "Gêneros (" + m.totalGeneros + ")", itens: porMapa(contarPor(figurinhas, function (f) { return f.genero; }), "genero", function (_k, grp) { return grp[0].familia || "Gênero"; }, true) }
        ]
      };
    }

    if (id === "conservacao") {
      var fx = [
        ["CR", "Criticamente em Perigo (CR)", "MMA 148/2022 ou IUCN", true],
        ["EN", "Em Perigo (EN)", "MMA 148/2022 ou IUCN", true],
        ["VU", "Vulnerável (VU)", "MMA 148/2022 ou IUCN", true],
        ["EXT", "Extinta / Regionalmente extinta", "EW, EX ou RE", true],
        ["CITES-I", "CITES Anexo I", "Comércio internacional estrito", true],
        ["CITES-II", "CITES Anexo II", "Comércio internacional controlado", false],
        ["CITES-III", "CITES Anexo III", "Proteção nacional declarada", false],
        ["NT", "Quase Ameaçada (NT)", "Lista global IUCN", false],
        ["LC", "Pouco Preocupante (LC)", "Lista global IUCN", false],
        ["sem_aval", "Sem avaliação disponível", "Sem categoria registrada na foto", false]
      ];
      return {
        titulo: "Status de conservação", desc: "Ameaçadas (MMA/IUCN) separadas dos anexos comerciais da CITES. Uma mesma espécie pode aparecer em mais de uma faixa.",
        abas: [{ id: "cat", label: "Categorias", itens: fx.map(function (t) { var g = filtrarLista(figurinhas, { tipo: "conservacao", valor: t[0] }); return { label: t[1], sub: t[2], count: g.length, especial: t[3], thumb: g[0] ? (g[0].thumb || g[0].hd) : "", flt: { tipo: "conservacao", valor: t[0], rotulo: t[1], origemCard: id } }; }).filter(function (x) { return x.count > 0; }) }]
      };
    }

    if (id === "premiadas") {
      var gs = [
        ["todas", "Todas as premiadas", "Com sobreposição entre critérios abaixo", true],
        ["ameacada", "Ameaçadas (MMA / IUCN)", "CR, CR (PEX), EN e VU", true],
        ["cites", "CITES Anexo I", "Proteção máxima ao comércio", true],
        ["endemica", "Endêmicas do Brasil", "Ocorrem somente no país", true],
        ["favorita", "Favoritas do fotógrafo", "Destaques escolhidos ao publicar", false]
      ];
      return {
        titulo: "Figurinhas premiadas", desc: "Critérios oficiais e destaques pessoais reunidos com transparência (uma mesma ave pode atender a mais de um critério).",
        abas: [{ id: "crit", label: "Por critério", itens: gs.map(function (t) { var g = filtrarLista(figurinhas, { tipo: "premiadas", valor: t[0] }); return { label: t[1], sub: t[2], count: g.length, especial: t[3], thumb: g[0] ? (g[0].thumb || g[0].hd) : "", flt: { tipo: "premiadas", valor: t[0], rotulo: t[1], origemCard: id } }; }).filter(function (x) { return x.count > 0; }) }]
      };
    }

    return {
      titulo: "Coleção e notas", desc: "Recortes práticos para revisar e aproveitar suas histórias de campo.",
      abas: [{
        id: "rec", label: "Recortes",
        itens: [
          { label: "Com notas de campo", sub: "Relatos e observações escritas por você", count: m.comNota, flt: { tipo: "com_nota", valor: "1", rotulo: "Com notas de campo", origemCard: id } },
          { label: "Espécies com várias fotos", sub: "Somente espécies com mais de um registro", count: m.variasFotos, flt: { tipo: "varias_fotos", valor: "1", rotulo: "Espécies com várias fotos", origemCard: id } },
          { label: "Acima de espécie (a confirmar)", sub: "Registros em gênero sp., família ou ordem", count: m.acimaEspecie, flt: { tipo: "acima_especie", valor: "1", rotulo: "Acima de espécie", origemCard: id } },
          { label: "Sem data registrada", sub: "Fotos sem Data Original no EXIF", count: m.semData, flt: { tipo: "ano", valor: "sem_data", rotulo: "Sem data", origemCard: id } }
        ].filter(function (x) { return x.count > 0; })
      }]
    };
  }

  function renderExplorar() {
    explorarEl.innerHTML = "";
    explorarEl.appendChild(criarHeaderExplorar());
    var m = calcularMetricas();

    if (subVisaoExp === "hub") {
      var hero = el("div", "exp-hero");
      var left = el("div");
      var h1 = el("h1", "", "Explorar álbum");
      h1.tabIndex = -1;
      left.appendChild(h1);
      var sub = el("p", "exp-sub");
      sub.innerHTML = escHtml(dadosAlbum.titulo) + " · <strong>" + m.totalEspecies + "</strong> " + (m.totalEspecies === 1 ? "espécie" : "espécies") + " · <strong>" + m.totalFigurinhas + "</strong> " + (m.totalFigurinhas === 1 ? "figurinha" : "figurinhas") + (m.totalBiomas > 0 ? " · <strong>" + m.totalBiomas + "</strong> " + (m.totalBiomas === 1 ? "bioma" : "biomas") : "");
      left.appendChild(sub);
      hero.appendChild(left);

      var acs = el("div", "exp-hero-acoes");
      var toggle = el("div", "modo-cards-toggle");
      toggle.setAttribute("role", "group");
      toggle.setAttribute("aria-label", "Visual dos cartões");
      [["p1", "Limpo"], ["p2", "Fotos"]].forEach(function (op) {
        var b = el("button", "modo-cards-btn", op[1]);
        b.type = "button";
        b.setAttribute("aria-pressed", modoCards === op[0] ? "true" : "false");
        b.addEventListener("click", function () {
          modoCards = op[0];
          storageSet("ibirder_stamps_cards", modoCards);
          renderExplorar();
        });
        toggle.appendChild(b);
      });
      acs.appendChild(toggle);

      var bTodas = el("button", "btn btn-primario btn-compacto", "Ver todas (" + m.totalFigurinhas + ")");
      bTodas.type = "button";
      bTodas.addEventListener("click", function () { abrirGradeComFiltro({ tipo: "todas", valor: "", rotulo: "Todas as figurinhas" }); });
      acs.appendChild(bTodas);
      hero.appendChild(acs);
      explorarEl.appendChild(hero);
      explorarEl.appendChild(criarSecaoBusca());
      explorarEl.appendChild(renderHubCards(m));
    } else {
      var dd = dadosDrilldown(cardDrill || "localizacao");
      var aba = dd.abas.find(function (a) { return a.id === abaDrill; }) || dd.abas[0];
      abaDrill = aba.id;

      var bc = el("nav", "breadcrumb");
      bc.setAttribute("aria-label", "Caminho de navegação");
      var bcCapa = el("button", "", "Capa"); bcCapa.type = "button"; bcCapa.addEventListener("click", function () { definirVisao("capa"); }); bc.appendChild(bcCapa);
      bc.appendChild(el("span", "bc-sep", "›"));
      var bcExp = el("button", "", "Explorar"); bcExp.type = "button"; bcExp.addEventListener("click", function () { subVisaoExp = "hub"; cardDrill = null; renderExplorar(); }); bc.appendChild(bcExp);
      bc.appendChild(el("span", "bc-sep", "›"));
      var bcAt = el("span", "bc-atual", dd.titulo); bcAt.setAttribute("aria-current", "page"); bc.appendChild(bcAt);
      explorarEl.appendChild(bc);

      var painel = el("section", "painel-drill");
      var cab = el("div", "drill-cabeca");
      var ti = el("div");
      var h1d = el("h1", "", dd.titulo); h1d.tabIndex = -1; ti.appendChild(h1d);
      ti.appendChild(el("p", "drill-desc", dd.desc));
      cab.appendChild(ti);
      var bVolt = el("button", "btn btn-fantasma", "← Voltar às categorias"); bVolt.type = "button"; bVolt.addEventListener("click", function () { subVisaoExp = "hub"; cardDrill = null; renderExplorar(); }); cab.appendChild(bVolt);
      painel.appendChild(cab);

      if (dd.abas.length > 1) {
        var abasEl = el("div", "drill-abas");
        abasEl.setAttribute("role", "tablist");
        dd.abas.forEach(function (a) {
          var b = el("button", "chip" + (a.id === aba.id ? " ativo" : ""), a.label);
          b.type = "button";
          b.setAttribute("role", "tab");
          b.setAttribute("aria-selected", a.id === aba.id ? "true" : "false");
          b.addEventListener("click", function () { abaDrill = a.id; filtroDrill = ""; renderExplorar(); });
          abasEl.appendChild(b);
        });
        painel.appendChild(abasEl);
      }

      if (aba.mapa) {
        var mapWrap = el("div");
        painel.appendChild(mapWrap);
        renderAbaMapa(mapWrap);
      } else {
        if (aba.itens.length > 12) {
          var fi = el("div", "drill-filtro-inline");
          var inpF = el("input"); inpF.type = "search"; inpF.placeholder = "Filtrar lista..."; inpF.value = filtroDrill;
          inpF.addEventListener("input", function () { filtroDrill = inpF.value || ""; renderListaDrill(); });
          fi.appendChild(inpF);
          painel.appendChild(fi);
        }
        var listaWrap = el("div");
        painel.appendChild(listaWrap);

        function renderListaDrill() {
          listaWrap.innerHTML = "";
          var q = norm(filtroDrill);
          var vis = aba.itens.filter(function (it) { return !q || norm(it.label + " " + it.sub).indexOf(q) >= 0; });
          var g = el("div", "drill-grade");
          vis.forEach(function (it) {
            var b = el("button", "drill-item" + (it.especial ? " especial" : ""));
            b.type = "button";
            var esq = el("span", "drill-item-esq");
            if (it.thumb) {
              var im = el("img", "drill-thumb"); im.src = it.thumb; im.alt = ""; im.loading = "lazy"; im.decoding = "async"; esq.appendChild(im);
            } else {
              var ic = el("span", "ac-icone" + (it.especial ? " especial" : "")); ic.innerHTML = IC.esc; esq.appendChild(ic);
            }
            var tx = el("span");
            tx.appendChild(el("span", "drill-item-titulo" + (it.italico ? " italico" : ""), it.label));
            if (it.sub) tx.appendChild(el("span", "drill-item-sub", it.sub));
            esq.appendChild(tx);
            b.appendChild(esq);
            b.appendChild(el("span", "drill-count", String(it.count)));
            b.addEventListener("click", function () { abrirGradeComFiltro(it.flt); });
            g.appendChild(b);
          });
          listaWrap.appendChild(g);
          if (aba.extras && aba.extras.length && !q) {
            listaWrap.appendChild(el("p", "drill-secao-titulo", "Privacidade e conservação"));
            var ge = el("div", "drill-grade");
            aba.extras.forEach(function (it) {
              var b = el("button", "drill-item especial");
              b.type = "button";
              var esq = el("span", "drill-item-esq");
              var ic = el("span", "ac-icone especial"); ic.innerHTML = IC.esc; esq.appendChild(ic);
              var tx = el("span"); tx.appendChild(el("span", "drill-item-titulo", it.label)); tx.appendChild(el("span", "drill-item-sub", it.sub)); esq.appendChild(tx);
              b.appendChild(esq); b.appendChild(el("span", "drill-count", String(it.count)));
              b.addEventListener("click", function () { abrirGradeComFiltro(it.flt); });
              ge.appendChild(b);
            });
            listaWrap.appendChild(ge);
          }
        }
        renderListaDrill();
      }
      explorarEl.appendChild(painel);
    }
    atualizarBotoesTema();
  }

  /* ==================================================================
     PÁGINA TAXONOMIA (Ordens → Famílias com ícones e carimbo) & FAMÍLIA
     ================================================================== */
  function carregarCatalogoFamilias() {
    if (catalogoFamilias) return Promise.resolve(catalogoFamilias);
    if (catalogoFamiliasPromise) return catalogoFamiliasPromise;
    var versao = document.documentElement.getAttribute("data-versao") || "";
    var url = "assets/familias_catalogo.json" + (versao ? ("?v=" + encodeURIComponent(versao)) : "");
    catalogoFamiliasPromise = fetch(url)
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (d) { catalogoFamilias = d; return d; })
      .catch(function () { catalogoFamiliasPromise = null; return null; });
    return catalogoFamiliasPromise;
  }

  function criarHeaderTax(onVoltar, rotuloVoltar, listaSlides) {
    var topo = el("header", "exp-topo");
    topo.appendChild(criarMarca());
    var dir = el("div", "topo-controles");
    var bVolt = el("button", "btn btn-fantasma btn-voltar-capa-exp", rotuloVoltar || "← Explorar");
    bVolt.type = "button";
    bVolt.addEventListener("click", onVoltar);
    dir.appendChild(bVolt);

    if (listaSlides && listaSlides.length) {
      var bApres = el("button", "btn btn-fantasma btn-apres-exp", "Apresentação");
      bApres.type = "button";
      bApres.addEventListener("click", function () { abrirApresentacao(0, listaSlides); });
      dir.appendChild(bApres);
    }

    dir.appendChild(criarControlesTopo("", false, "Estilo"));
    topo.appendChild(dir);
    return topo;
  }

  function criarCarimbo(qtd) {
    var car = el("span", "familia-carimbo");
    car.setAttribute("aria-label", plural(qtd, "registro", "registros"));
    car.appendChild(el("span", "carimbo-num", String(qtd)));
    car.appendChild(el("span", "carimbo-rot", "reg."));
    return car;
  }

  function criarCartaoFigurinha(f, listaContexto, idx) {
    var card = el("button", "figurinha" + (ehPremiada(f) ? " especial" : ""));
    card.type = "button";
    card.addEventListener("click", function () { abrirModalLista(listaContexto, idx); });
    var wrap = el("div", "foto-wrap");
    var img = el("img");
    img.src = f.thumb || f.hd;
    img.loading = "lazy";
    img.decoding = "async";
    img.alt = f.nome_comum || f.nome_cientifico || "Ave";
    wrap.appendChild(img);
    var badges = el("div", "badges-card");
    badges.appendChild(el("span", "selo-num", fmtNumero(f.numero)));
    var dirB = el("span", "badges-dir");
    var rot = rotuloSeloCurto(f);
    if (rot) {
      var extra = (f.selos || []).length > 1 ? " +" + ((f.selos || []).length - 1) : "";
      dirB.appendChild(el("span", "selo-especial", rot + extra));
    }
    if (f.local && f.local.precisao_gps === "exata") dirB.appendChild(el("span", "selo-gps", "GPS"));
    badges.appendChild(dirB);
    wrap.appendChild(badges);
    var leg = el("div", "legenda");
    leg.appendChild(el("p", "comum", f.nome_comum || rotuloCientifico(f) || "Espécie"));
    if (f.nome_cientifico) leg.appendChild(el("p", "cientifico", rotuloCientifico(f)));
    var loc = fmtLocal(f.local);
    if (loc) leg.appendChild(el("p", "meta", loc));
    card.appendChild(wrap);
    card.appendChild(leg);
    return card;
  }

  function indexarRegistrosTaxonomia() {
    var porFamilia = {};
    var soOrdem = {};
    figurinhas.forEach(function (f) {
      var fam = f.familia ? String(f.familia).trim() : "";
      var ord = f.ordem ? String(f.ordem).trim() : "";
      if (fam) {
        if (!porFamilia[fam]) porFamilia[fam] = [];
        porFamilia[fam].push(f);
      } else if (ord) {
        if (!soOrdem[ord]) soOrdem[ord] = [];
        soOrdem[ord].push(f);
      }
    });
    return { porFamilia: porFamilia, soOrdem: soOrdem };
  }

  function statsDaFamilia(regs) {
    var espSet = {};
    var genSet = {};
    var temPrem = false;
    (regs || []).forEach(function (f) {
      if (f.rank === "especie" && f.nome_cientifico) espSet[f.nome_cientifico.toLowerCase()] = true;
      if (f.genero) genSet[f.genero] = true;
      if (ehPremiada(f)) temPrem = true;
    });
    return {
      registros: (regs || []).length,
      especies: Object.keys(espSet).length,
      generos: Object.keys(genSet).sort(),
      premiada: temPrem
    };
  }

  function famCombinaBusca(fam, ordObj, regs, qNorm) {
    if (!qNorm) return true;
    var campos = [
      fam.id,
      fam.nome_pt,
      ordObj ? ordObj.id : fam.ordem,
      fam.especie_icone,
      fam.especie_icone_pt
    ].concat(fam.exemplos_br || []);
    (regs || []).forEach(function (f) {
      campos.push(f.nome_cientifico || "", f.nome_comum || "", f.nome_ingles || "", f.genero || "");
    });
    var alvo = norm(campos.join(" "));
    return alvo.indexOf(qNorm) >= 0;
  }

  function renderTaxonomia() {
    taxonomiaEl.innerHTML = "";
    taxonomiaEl.appendChild(criarHeaderTax(function () {
      subVisaoExp = "hub";
      cardDrill = null;
      definirVisao("explorar", { forcar: true });
    }, "← Explorar", figurinhas));

    var bc = el("nav", "breadcrumb");
    bc.setAttribute("aria-label", "Caminho de navegação");
    var bcCapa = el("button", "", "Capa"); bcCapa.type = "button"; bcCapa.addEventListener("click", function () { definirVisao("capa"); }); bc.appendChild(bcCapa);
    bc.appendChild(el("span", "bc-sep", "›"));
    var bcExp = el("button", "", "Explorar"); bcExp.type = "button"; bcExp.addEventListener("click", function () { subVisaoExp = "hub"; cardDrill = null; definirVisao("explorar", { forcar: true }); }); bc.appendChild(bcExp);
    bc.appendChild(el("span", "bc-sep", "›"));
    var bcAt = el("span", "bc-atual", "Taxonomia"); bcAt.setAttribute("aria-current", "page"); bc.appendChild(bcAt);
    taxonomiaEl.appendChild(bc);

    var cab = el("div", "tax-cabeca");
    var cabEsq = el("div");
    var h1 = el("h1", "", "Taxonomia das aves");
    h1.tabIndex = -1;
    cabEsq.appendChild(h1);
    var subEl = el("p", "tax-sub", "Carregando ordens e famílias...");
    cabEsq.appendChild(subEl);
    cab.appendChild(cabEsq);

    var progWrap = el("div", "tax-progresso-wrap");
    var progTopo = el("div", "tax-progresso-topo");
    var progTexto = el("span", "", "");
    var progPct = el("strong", "", "");
    progTopo.appendChild(progTexto);
    progTopo.appendChild(progPct);
    var progLinha = el("div", "progresso-linha");
    var progFill = el("div", "progresso-barra");
    progFill.style.width = "0%";
    progLinha.appendChild(progFill);
    progWrap.appendChild(progTopo);
    progWrap.appendChild(progLinha);
    cab.appendChild(progWrap);
    taxonomiaEl.appendChild(cab);

    var controles = el("div", "tax-controles");
    var box = el("div", "busca-campo-box");
    var lupa = el("span", "busca-lupa"); lupa.innerHTML = IC.lupa; box.appendChild(lupa);
    var inp = el("input", "busca-input");
    inp.id = "tax-busca";
    inp.type = "search";
    inp.autocomplete = "off";
    inp.value = termoTax;
    inp.setAttribute("aria-label", "Buscar família, ordem, nome popular ou espécie registrada");
    inp.placeholder = window.innerWidth <= 520 ? "Buscar família, ordem ou ave..." : "Buscar família, nome popular, ordem ou espécie fotografada...";
    box.appendChild(inp);

    var atalho = el("span", "busca-atalho", "/");
    atalho.setAttribute("aria-hidden", "true");
    atalho.hidden = Boolean(termoTax.trim());
    box.appendChild(atalho);

    var btnLimpar = el("button", "busca-limpar", "✕");
    btnLimpar.type = "button";
    btnLimpar.setAttribute("aria-label", "Limpar busca de taxonomia");
    btnLimpar.hidden = !termoTax.trim();
    box.appendChild(btnLimpar);
    controles.appendChild(box);

    var barraFiltros = el("div", "tax-barra-filtros");
    var esqFiltros = el("div", "tax-filtros-esq");

    var lblSwitch = el("label", "tax-switch");
    var chkBr = document.createElement("input");
    chkBr.type = "checkbox";
    chkBr.id = "chk-somente-brasil";
    chkBr.checked = somenteBrasilTax;
    var trilho = el("span", "tax-switch-trilho");
    trilho.setAttribute("aria-hidden", "true");
    lblSwitch.appendChild(chkBr);
    lblSwitch.appendChild(trilho);
    lblSwitch.appendChild(document.createTextNode("Somente Brasil"));
    esqFiltros.appendChild(lblSwitch);

    var statusWrap = el("div", "tax-status-chips");
    statusWrap.setAttribute("role", "group");
    statusWrap.setAttribute("aria-label", "Filtrar famílias por status");
    var btnsStatus = {};
    [["todas", "Todas"], ["colecionadas", "Colecionadas"], ["faltam", "Faltam"]].forEach(function (op) {
      var b = el("button", "chip" + (statusFiltroTax === op[0] ? " ativo" : ""), op[1]);
      b.type = "button";
      b.setAttribute("data-tax-status", op[0]);
      b.setAttribute("aria-pressed", statusFiltroTax === op[0] ? "true" : "false");
      b.addEventListener("click", function () {
        statusFiltroTax = op[0];
        Object.keys(btnsStatus).forEach(function (k) {
          var at = k === statusFiltroTax;
          btnsStatus[k].classList.toggle("ativo", at);
          btnsStatus[k].setAttribute("aria-pressed", at ? "true" : "false");
        });
        atualizarListaOrdens();
      });
      btnsStatus[op[0]] = b;
      statusWrap.appendChild(b);
    });
    esqFiltros.appendChild(statusWrap);
    barraFiltros.appendChild(esqFiltros);

    var contLinha = el("span", "tax-contador-linha", "");
    contLinha.setAttribute("aria-live", "polite");
    barraFiltros.appendChild(contLinha);
    controles.appendChild(barraFiltros);
    taxonomiaEl.appendChild(controles);

    var avisoFora = el("div", "tax-aviso-fora");
    avisoFora.hidden = true;
    taxonomiaEl.appendChild(avisoFora);

    var ordensContainer = el("div", "ordens-lista");
    taxonomiaEl.appendChild(ordensContainer);

    var creditoEl = el("p", "tax-credito");
    creditoEl.hidden = true;
    taxonomiaEl.appendChild(creditoEl);

    var catLocal = null;

    function atualizarListaOrdens() {
      if (!catLocal) return;
      var idxRegs = indexarRegistrosTaxonomia();
      var famMap = {};
      (catLocal.familias || []).forEach(function (f) { famMap[f.id] = f; });
      var ordMap = {};
      (catLocal.ordens || []).forEach(function (o) { ordMap[o.id] = o; });

      var qNorm = norm(termoTax);
      var escopoFams = (catLocal.familias || []).filter(function (f) { return !somenteBrasilTax || f.brasil; });
      var colNoEscopo = escopoFams.filter(function (f) { return (idxRegs.porFamilia[f.id] || []).length > 0; }).length;
      var faltamNoEscopo = escopoFams.length - colNoEscopo;
      var pct = escopoFams.length ? Math.round((colNoEscopo / escopoFams.length) * 100) : 0;

      var ordensEscopoCount = (catLocal.ordens || []).filter(function (o) { return !somenteBrasilTax || o.brasil; }).length;
      subEl.innerHTML = (somenteBrasilTax ? "Brasil" : "Mundo") + " · <strong>" + ordensEscopoCount + "</strong> ordens · <strong>" + escopoFams.length + "</strong> famílias agrupadas por ordem taxonômica";
      progTexto.textContent = colNoEscopo + " de " + escopoFams.length + " famílias com registros";
      progPct.textContent = pct + "%";
      progFill.style.width = pct + "%";

      btnsStatus.todas.textContent = "Todas (" + escopoFams.length + ")";
      btnsStatus.colecionadas.textContent = "Colecionadas (" + colNoEscopo + ")";
      btnsStatus.faltam.textContent = "Faltam (" + faltamNoEscopo + ")";

      // Aviso se houver registros de família fora do Brasil enquanto "Somente Brasil" estiver ligado
      var extrasFora = (catLocal.familias || []).filter(function (f) {
        return !f.brasil && (idxRegs.porFamilia[f.id] || []).length > 0;
      });
      if (somenteBrasilTax && extrasFora.length > 0) {
        avisoFora.hidden = false;
        avisoFora.innerHTML = "";
        avisoFora.appendChild(el("span", "", "Você tem registros em " + plural(extrasFora.length, "família fora do Brasil", "famílias fora do Brasil") + " (" + extrasFora.map(function (x) { return x.id; }).join(", ") + ")."));
        var bVerMundo = el("button", "btn btn-secundario btn-compacto", "Mostrar famílias do mundo");
        bVerMundo.type = "button";
        bVerMundo.addEventListener("click", function () {
          somenteBrasilTax = false;
          chkBr.checked = false;
          storageSet("ibirder_stamps_somente_brasil", "0");
          atualizarListaOrdens();
        });
        avisoFora.appendChild(bVerMundo);
      } else {
        avisoFora.hidden = true;
      }

      ordensContainer.innerHTML = "";
      var ordensVisiveis = 0;
      var familiasVisiveis = 0;

      (catLocal.ordens || []).forEach(function (ordObj) {
        if (somenteBrasilTax && !ordObj.brasil) return;
        var famsDaOrdem = (ordObj.familias || []).map(function (fid) { return famMap[fid]; }).filter(Boolean);
        if (somenteBrasilTax) famsDaOrdem = famsDaOrdem.filter(function (f) { return f.brasil; });

        var famsFiltradas = famsDaOrdem.filter(function (fam) {
          var regs = idxRegs.porFamilia[fam.id] || [];
          if (statusFiltroTax === "colecionadas" && regs.length === 0) return false;
          if (statusFiltroTax === "faltam" && regs.length > 0) return false;
          return famCombinaBusca(fam, ordObj, regs, qNorm);
        });
        if (!famsFiltradas.length) return;

        ordensVisiveis += 1;
        familiasVisiveis += famsFiltradas.length;

        var totalColOrdem = famsDaOrdem.filter(function (f) { return (idxRegs.porFamilia[f.id] || []).length > 0; }).length;
        var totalRegOrdem = 0;
        famsDaOrdem.forEach(function (f) { totalRegOrdem += (idxRegs.porFamilia[f.id] || []).length; });
        var extraOrd = idxRegs.soOrdem[ordObj.id] || [];

        var sec = el("section", "ordem-bloco");
        sec.setAttribute("data-ordem-id", ordObj.id);
        var oCab = el("div", "ordem-cabeca");
        var oTit = el("div", "ordem-titulo-wrap");
        oTit.appendChild(el("h2", "", ordObj.id));
        if (ordObj.nome_pt) oTit.appendChild(el("span", "ordem-pt", ordObj.nome_pt));
        oCab.appendChild(oTit);

        var oMeta = el("div", "ordem-meta");
        var resumoTxt = totalColOrdem + " de " + famsDaOrdem.length + (famsDaOrdem.length === 1 ? " família" : " famílias");
        if (totalRegOrdem > 0) resumoTxt += " · " + plural(totalRegOrdem, "reg.", "regs.");
        oMeta.appendChild(el("span", totalColOrdem > 0 ? "" : "", resumoTxt));
        if (extraOrd.length > 0) {
          var bOrd = el("button", "ordem-chip-extra", "+" + extraOrd.length + " em nível de ordem");
          bOrd.type = "button";
          bOrd.addEventListener("click", function () {
            abrirGradeComFiltro({ tipo: "ordem", valor: ordObj.id, rotulo: "Ordem: " + ordObj.id });
          });
          oMeta.appendChild(bOrd);
        }
        oCab.appendChild(oMeta);
        sec.appendChild(oCab);

        var gradeFam = el("div", "familias-grade");
        famsFiltradas.forEach(function (fam) {
          var regs = idxRegs.porFamilia[fam.id] || [];
          var st = statsDaFamilia(regs);
          var temReg = st.registros > 0;
          var card = el("button", "familia-card" + (temReg ? " colecionada" : "") + (st.premiada ? " premiada" : ""));
          card.type = "button";
          card.setAttribute("data-familia-id", fam.id);
          card.setAttribute(
            "aria-label",
            fam.id + (fam.nome_pt ? " (" + fam.nome_pt + ")" : "") + " — " +
            (temReg ? plural(st.registros, "registro", "registros") : "sem registros ainda")
          );
          card.addEventListener("click", function () { abrirPaginaFamilia(fam.id); });

          var palco = el("div", "familia-icone-palco");
          var im = el("img", "familia-icone-img");
          im.src = fam.icone;
          im.alt = "";
          im.loading = "lazy";
          im.decoding = "async";
          palco.appendChild(im);
          if (temReg) palco.appendChild(criarCarimbo(st.registros));
          card.appendChild(palco);

          var corpo = el("div", "familia-corpo");
          corpo.appendChild(el("span", "familia-nome", fam.id));
          if (fam.nome_pt) corpo.appendChild(el("span", "familia-pt", fam.nome_pt));
          var refEsp = (somenteBrasilTax && fam.especies_br > 0) ? fam.especies_br : fam.especies_mundo;
          if (temReg) {
            var metaTxt = st.especies > 0
              ? (plural(st.especies, "esp.", "esp.") + " · " + plural(st.registros, "reg.", "regs."))
              : plural(st.registros, "registro", "registros");
            corpo.appendChild(el("span", "familia-meta", metaTxt));
            if (refEsp > 0 && st.especies > 0) {
              var bar = el("span", "familia-barra");
              var fill = el("span");
              fill.style.width = Math.min(100, Math.max(6, Math.round((st.especies / refEsp) * 100))) + "%";
              bar.appendChild(fill);
              corpo.appendChild(bar);
            }
          } else {
            corpo.appendChild(el("span", "familia-meta", refEsp + (somenteBrasilTax && fam.especies_br > 0 ? " esp. no Brasil" : " esp. no mundo")));
          }
          card.appendChild(corpo);
          gradeFam.appendChild(card);
        });
        sec.appendChild(gradeFam);
        ordensContainer.appendChild(sec);
      });

      if (!familiasVisiveis) {
        var vz = el("div", "tax-vazio");
        vz.appendChild(el("p", "", "Nenhuma família encontrada para os filtros atuais."));
        var vac = el("div", "acoes");
        if (termoTax.trim() || statusFiltroTax !== "todas") {
          var bl = el("button", "btn btn-secundario btn-compacto", "Limpar filtros");
          bl.type = "button";
          bl.addEventListener("click", function () {
            termoTax = "";
            inp.value = "";
            btnLimpar.hidden = true;
            atalho.hidden = false;
            statusFiltroTax = "todas";
            Object.keys(btnsStatus).forEach(function (k) {
              var at = k === "todas";
              btnsStatus[k].classList.toggle("ativo", at);
              btnsStatus[k].setAttribute("aria-pressed", at ? "true" : "false");
            });
            atualizarListaOrdens();
            inp.focus();
          });
          vac.appendChild(bl);
        }
        if (somenteBrasilTax) {
          var bm = el("button", "btn btn-primario btn-compacto", "Incluir famílias do mundo");
          bm.type = "button";
          bm.addEventListener("click", function () {
            somenteBrasilTax = false;
            chkBr.checked = false;
            storageSet("ibirder_stamps_somente_brasil", "0");
            atualizarListaOrdens();
          });
          vac.appendChild(bm);
        }
        vz.appendChild(vac);
        ordensContainer.appendChild(vz);
      }

      contLinha.textContent = plural(familiasVisiveis, "família", "famílias") + " em " + plural(ordensVisiveis, "ordem", "ordens");
    }

    inp.addEventListener("input", function () {
      termoTax = inp.value || "";
      btnLimpar.hidden = !termoTax.trim();
      atalho.hidden = Boolean(termoTax.trim());
      atualizarListaOrdens();
    });
    inp.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && inp.value) {
        ev.preventDefault();
        inp.value = "";
        termoTax = "";
        btnLimpar.hidden = true;
        atalho.hidden = false;
        atualizarListaOrdens();
      }
    });
    btnLimpar.addEventListener("click", function () {
      inp.value = "";
      termoTax = "";
      btnLimpar.hidden = true;
      atalho.hidden = false;
      atualizarListaOrdens();
      inp.focus();
    });
    chkBr.addEventListener("change", function () {
      somenteBrasilTax = chkBr.checked;
      storageSet("ibirder_stamps_somente_brasil", somenteBrasilTax ? "1" : "0");
      atualizarListaOrdens();
    });

    carregarCatalogoFamilias().then(function (cat) {
      if (visaoAtual !== "taxonomia") return;
      if (!cat) {
        subEl.textContent = "Catálogo de famílias indisponível.";
        ordensContainer.innerHTML = "";
        ordensContainer.appendChild(el("div", "tax-vazio", "Não foi possível carregar o catálogo de famílias neste ambiente."));
        return;
      }
      catLocal = cat;
      atualizarListaOrdens();
      if (cat.credito && cat.credito.texto) {
        creditoEl.hidden = false;
        creditoEl.innerHTML = "";
        creditoEl.appendChild(document.createTextNode(cat.credito.texto + " "));
        if (cat.credito.url) {
          var aCred = el("a", "", "Ver fonte ↗");
          aCred.href = cat.credito.url;
          aCred.target = "_blank";
          aCred.rel = "noopener noreferrer";
          creditoEl.appendChild(aCred);
        }
      }
    });

    atualizarBotoesTema();
  }

  function renderFamilia() {
    var famId = familiaAtual;
    var regsFam = figurinhas.filter(function (f) {
      return f.familia && String(f.familia).toLowerCase() === String(famId).toLowerCase();
    });

    familiaEl.innerHTML = "";
    familiaEl.appendChild(criarHeaderTax(function () {
      definirVisao("taxonomia");
    }, "← Famílias", regsFam));

    var bc = el("nav", "breadcrumb");
    bc.setAttribute("aria-label", "Caminho de navegação");
    var bcCapa = el("button", "", "Capa"); bcCapa.type = "button"; bcCapa.addEventListener("click", function () { definirVisao("capa"); }); bc.appendChild(bcCapa);
    bc.appendChild(el("span", "bc-sep", "›"));
    var bcExp = el("button", "", "Explorar"); bcExp.type = "button"; bcExp.addEventListener("click", function () { subVisaoExp = "hub"; cardDrill = null; definirVisao("explorar", { forcar: true }); }); bc.appendChild(bcExp);
    bc.appendChild(el("span", "bc-sep", "›"));
    var bcTax = el("button", "", "Taxonomia"); bcTax.type = "button"; bcTax.addEventListener("click", function () { definirVisao("taxonomia"); }); bc.appendChild(bcTax);
    bc.appendChild(el("span", "bc-sep", "›"));
    var bcAt = el("span", "bc-atual", famId || "Família"); bcAt.setAttribute("aria-current", "page"); bc.appendChild(bcAt);
    familiaEl.appendChild(bc);

    var conteudoWrap = el("div");
    conteudoWrap.style.display = "flex";
    conteudoWrap.style.flexDirection = "column";
    conteudoWrap.style.gap = "18px";
    familiaEl.appendChild(conteudoWrap);

    function desenhar(cat) {
      conteudoWrap.innerHTML = "";
      var info = null;
      var ordInfo = null;
      if (cat && Array.isArray(cat.familias)) {
        info = cat.familias.find(function (x) { return x.id.toLowerCase() === String(famId).toLowerCase(); }) || null;
        if (info) {
          famId = info.id;
          familiaAtual = info.id;
          bcAt.textContent = info.id;
          ordInfo = (cat.ordens || []).find(function (o) { return o.id === info.ordem; }) || null;
        }
      }
      var st = statsDaFamilia(regsFam);
      var temReg = st.registros > 0;
      var ordemNome = info ? info.ordem : (regsFam[0] && regsFam[0].ordem) || "";
      var ordemPt = ordInfo ? ordInfo.nome_pt : "";

      var hero = el("section", "familia-hero" + (temReg ? " colecionada" : "") + (st.premiada ? " premiada" : ""));
      var palco = el("div", "familia-hero-palco" + (temReg ? "" : " sem-registro") + (st.premiada ? " premiada" : ""));
      var imgSrc = info ? info.icone : (regsFam[0] ? (regsFam[0].thumb || regsFam[0].hd) : "");
      if (imgSrc) {
        var im = el("img");
        im.src = imgSrc;
        im.alt = info ? (info.id + (info.nome_pt ? " — " + info.nome_pt : "")) : famId;
        palco.appendChild(im);
      }
      if (temReg) palco.appendChild(criarCarimbo(st.registros));
      hero.appendChild(palco);

      var tx = el("div", "familia-hero-texto");
      if (ordemNome) tx.appendChild(el("span", "familia-kicker", "Ordem " + ordemNome + (ordemPt ? " · " + ordemPt : "")));
      var h1 = el("h1", "", info ? info.id : famId);
      h1.tabIndex = -1;
      tx.appendChild(h1);
      if (info && info.nome_pt) tx.appendChild(el("p", "familia-hero-pt", info.nome_pt));

      var partesM = [];
      partesM.push("<strong>" + st.registros + "</strong> " + (st.registros === 1 ? "registro" : "registros"));
      if (info && info.especies_br > 0) {
        partesM.push("<strong>" + st.especies + "</strong> de " + info.especies_br + " espécies no Brasil");
      } else if (info && info.especies_mundo > 0) {
        partesM.push("<strong>" + st.especies + "</strong> de " + info.especies_mundo + " espécies no mundo");
      } else {
        partesM.push("<strong>" + st.especies + "</strong> " + (st.especies === 1 ? "espécie" : "espécies"));
      }
      if (st.generos.length > 0) partesM.push("<strong>" + st.generos.length + "</strong> " + (st.generos.length === 1 ? "gênero" : "gêneros"));
      var metP = el("p", "familia-hero-metricas");
      metP.innerHTML = partesM.join(" · ");
      tx.appendChild(metP);

      var refEsp = (info && info.especies_br > 0) ? info.especies_br : (info ? info.especies_mundo : 0);
      if (temReg && refEsp > 0 && st.especies > 0) {
        var pl = el("div", "progresso-linha");
        pl.style.maxWidth = "340px";
        var pf = el("div", "progresso-barra");
        pf.style.width = Math.min(100, Math.max(4, Math.round((st.especies / refEsp) * 100))) + "%";
        if (st.premiada) pf.style.background = "var(--special-border)";
        pl.appendChild(pf);
        tx.appendChild(pl);
      }

      var acoes = el("div", "familia-hero-acoes");
      var bTodas = el("button", "btn btn-secundario btn-compacto", "← Todas as famílias");
      bTodas.type = "button";
      bTodas.addEventListener("click", function () { definirVisao("taxonomia"); });
      acoes.appendChild(bTodas);
      if (temReg) {
        var bApres = el("button", "btn btn-primario btn-compacto", "Apresentação da família");
        bApres.type = "button";
        bApres.addEventListener("click", function () { abrirApresentacao(0, regsFam); });
        acoes.appendChild(bApres);
      }
      tx.appendChild(acoes);
      hero.appendChild(tx);
      conteudoWrap.appendChild(hero);

      if (!temReg) {
        var vz = el("section", "familia-vazia");
        vz.appendChild(el("h2", "", "Nenhuma figurinha desta família ainda"));
        var desc = "Quando você fotografar e publicar uma ave de " + (info ? info.id : famId) + " pelo iBirder, o ícone acima ganhará cor e receberá o carimbo com a contagem de registros.";
        if (info && info.especies_br > 0) {
          desc += " Há " + info.especies_br + " espécies registradas no Brasil nesta família (" + info.especies_mundo + " no mundo).";
        } else if (info && info.especies_mundo > 0) {
          desc += " Esta família não tem registro no Brasil e reúne " + info.especies_mundo + " espécies no mundo.";
        }
        vz.appendChild(el("p", "", desc));
        if (info && info.exemplos_br && info.exemplos_br.length) {
          var exWrap = el("div", "familia-exemplos");
          exWrap.appendChild(el("span", "atalhos-label", "Exemplos no Brasil:"));
          info.exemplos_br.forEach(function (nm) {
            exWrap.appendChild(el("span", "familia-exemplo-pill", nm));
          });
          vz.appendChild(exWrap);
        }
        conteudoWrap.appendChild(vz);
        return;
      }

      // Filtros internos da família (chips de gênero + busca quando > 6 registros)
      var filtBar = el("div", "familia-filtros");
      var chipsGen = el("div", "tax-status-chips");
      var btnsGen = {};
      if (st.generos.length >= 2) {
        [["todos", "Todos os gêneros (" + regsFam.length + ")"]].concat(st.generos.map(function (g) {
          var cnt = regsFam.filter(function (f) { return f.genero === g; }).length;
          return [g, g + " (" + cnt + ")"];
        })).forEach(function (op) {
          var b = el("button", "chip" + (generoFiltroFam === op[0] ? " ativo" : ""), op[1]);
          b.type = "button";
          b.setAttribute("aria-pressed", generoFiltroFam === op[0] ? "true" : "false");
          if (op[0] !== "todos") b.classList.add("italico");
          b.addEventListener("click", function () {
            generoFiltroFam = op[0];
            Object.keys(btnsGen).forEach(function (k) {
              var at = k === generoFiltroFam;
              btnsGen[k].classList.toggle("ativo", at);
              btnsGen[k].setAttribute("aria-pressed", at ? "true" : "false");
            });
            atualizarGradeFam();
          });
          btnsGen[op[0]] = b;
          chipsGen.appendChild(b);
        });
        filtBar.appendChild(chipsGen);
      }

      var buscaFamWrap = null;
      if (regsFam.length > 6) {
        buscaFamWrap = el("div", "busca-wrap");
        var inpF = el("input");
        inpF.id = "fam-busca";
        inpF.type = "search";
        inpF.value = termoFam;
        inpF.placeholder = "Filtrar nesta família...";
        inpF.setAttribute("aria-label", "Filtrar figurinhas nesta família");
        inpF.addEventListener("input", function () {
          termoFam = inpF.value || "";
          atualizarGradeFam();
        });
        buscaFamWrap.appendChild(inpF);
        filtBar.appendChild(buscaFamWrap);
      }
      if (filtBar.childNodes.length) conteudoWrap.appendChild(filtBar);

      var gradeFam = el("section", "grade");
      gradeFam.setAttribute("aria-label", "Figurinhas da família " + (info ? info.id : famId));
      conteudoWrap.appendChild(gradeFam);

      var semResFam = el("p", "sem-resultados", "Nenhuma figurinha encontrada para este filtro na família.");
      semResFam.hidden = true;
      conteudoWrap.appendChild(semResFam);

      function atualizarGradeFam() {
        var qn = norm(termoFam);
        var vis = regsFam.filter(function (f) {
          if (generoFiltroFam !== "todos" && f.genero !== generoFiltroFam) return false;
          if (!qn) return true;
          var txt = norm([f.nome_comum, f.nome_cientifico, f.nome_ingles, f.genero, fmtLocal(f.local), f.nota].join(" "));
          return txt.indexOf(qn) >= 0;
        });
        gradeFam.innerHTML = "";
        vis.forEach(function (f, i) { gradeFam.appendChild(criarCartaoFigurinha(f, vis, i)); });
        semResFam.hidden = vis.length > 0;
      }
      atualizarGradeFam();
    }

    desenhar(catalogoFamilias);
    if (!catalogoFamilias) {
      carregarCatalogoFamilias().then(function (cat) {
        if (visaoAtual !== "familia" || !cat) return;
        desenhar(cat);
      });
    }
    atualizarBotoesTema();
  }

  /* ==================================================================
     MENU DE CAPAS + FILTROS + GRADE + MODAL HD + APRESENTAÇÃO
     ================================================================== */
  function renderBarraAlbum() {
    albumMarcaSlot.innerHTML = "";
    albumMarcaSlot.appendChild(criarMarca());
    albumControlesSlot.innerHTML = "";
    albumControlesSlot.appendChild(criarControlesTopo("", false, "Estilo"));
  }

  function renderCapa() {
    document.documentElement.setAttribute("data-capa", estiloAtual);
    if (estiloAtual === "galeria" && visaoAtual === "explorar") document.documentElement.setAttribute("data-visao", "explorar");
    var m = calcularMetricas();
    capaEl.innerHTML = "";
    if (estiloAtual === "caderno") capaEl.appendChild(renderCaderno(m));
    else if (estiloAtual === "vitrine") capaEl.appendChild(renderVitrine(m));
    else if (estiloAtual === "colecionador") capaEl.appendChild(renderColecionador(m));
    else if (estiloAtual === "galeria") capaEl.appendChild(renderGaleria(m));
    else capaEl.appendChild(renderMosaico(m));
    renderBarraAlbum();
    atualizarBotoesTema();
  }

  function montarMenuCapa() {
    menuCapa.innerHTML = "";
    menuCapa.appendChild(el("div", "menu-capa-titulo", "Estilo da capa"));
    CAPAS.forEach(function (c) {
      var btn = el("button", "menu-capa-item");
      btn.type = "button";
      btn.setAttribute("role", "menuitemradio");
      btn.setAttribute("aria-checked", c.id === estiloAtual ? "true" : "false");
      var txt = el("span"); txt.appendChild(el("strong", "", c.nome)); txt.appendChild(el("small", "", c.desc));
      btn.appendChild(txt);
      btn.appendChild(el("span", "menu-capa-check", c.id === estiloAtual ? "✓" : ""));
      btn.addEventListener("click", function () { fecharMenuCapa(true); selecionarCapa(c.id, true); });
      menuCapa.appendChild(btn);
    });
    if (storageGet("ibirder_stamps_capa") && storageGet("ibirder_stamps_capa_base") === estiloPadraoAlbum) {
      menuCapa.appendChild(el("div", "menu-capa-sep"));
      var reset = el("button", "menu-capa-reset", "Restaurar padrão do álbum");
      reset.type = "button";
      reset.setAttribute("role", "menuitem");
      reset.addEventListener("click", function () {
        storageDel("ibirder_stamps_capa");
        storageDel("ibirder_stamps_capa_base");
        fecharMenuCapa(true);
        selecionarCapa(estiloPadraoAlbum, false);
      });
      menuCapa.appendChild(reset);
    }
  }

  function posicionarMenuCapa(btn) {
    var rect = btn.getBoundingClientRect();
    var w = menuCapa.offsetWidth || 300;
    menuCapa.style.left = Math.min(window.innerWidth - w - 12, Math.max(12, rect.right - w)) + "px";
    menuCapa.style.top = Math.max(12, Math.min(window.innerHeight - 160, rect.bottom + 8)) + "px";
  }
  function alternarMenuCapa(btn) {
    if (!menuCapa.hidden) { fecharMenuCapa(false); return; }
    ultimoBtnCapa = btn;
    montarMenuCapa();
    menuCapa.hidden = false;
    posicionarMenuCapa(btn);
    btn.setAttribute("aria-expanded", "true");
    var ativo = menuCapa.querySelector('[aria-checked="true"]') || menuCapa.querySelector("button");
    if (ativo && ativo.focus) ativo.focus();
  }
  function fecharMenuCapa(restaurarFoco) {
    if (menuCapa.hidden) return;
    menuCapa.hidden = true;
    var btn = ultimoBtnCapa || document.getElementById("btn-capa");
    if (btn) { btn.setAttribute("aria-expanded", "false"); if (restaurarFoco && btn.focus) btn.focus(); }
  }
  function selecionarCapa(novoEstilo, persistir) {
    estiloAtual = normCapa(novoEstilo);
    if (persistir) {
      storageSet("ibirder_stamps_capa", estiloAtual);
      storageSet("ibirder_stamps_capa_base", estiloPadraoAlbum);
    }
    if (estiloAtual === "galeria" && visaoAtual === "grade" && !filtroExplorar) visaoAtual = "capa";
    document.documentElement.setAttribute("data-visao", visaoAtual);
    renderCapa();
    if (visaoAtual === "explorar") renderExplorar();
    renderFiltros();
    renderGrade();
  }

  function popularChips(container) {
    container.innerHTML = "";
    var opcoes = [];
    if (figurinhas.length > 0) {
      var biomas = {}, especiais = 0;
      figurinhas.forEach(function (f) {
        var b = f.local && f.local.bioma ? String(f.local.bioma).trim() : "";
        if (b) biomas[b] = (biomas[b] || 0) + 1;
        if (ehPremiada(f)) especiais += 1;
      });
      opcoes.push({ id: "todas", rotulo: "Todas (" + figurinhas.length + ")" });
      Object.keys(biomas).sort().forEach(function (b) { opcoes.push({ id: "bioma:" + b, rotulo: b + " (" + biomas[b] + ")" }); });
      if (especiais > 0) opcoes.push({ id: "especiais", rotulo: "Premiadas (" + especiais + ")" });
    } else {
      opcoes = [{ id: "todas", rotulo: "Todas" }, { id: "bioma:Mata Atlântica", rotulo: "Mata Atlântica" }, { id: "especiais", rotulo: "Premiadas" }];
    }
    opcoes.forEach(function (op) {
      var btn = el("button", "aba" + (filtroChipGaleria === op.id ? " ativa" : ""), op.rotulo);
      btn.type = "button";
      btn.setAttribute("aria-pressed", filtroChipGaleria === op.id ? "true" : "false");
      btn.addEventListener("click", function () {
        filtroExplorar = null;
        filtroChipGaleria = op.id;
        limiteGrade = LOTE_GRADE;
        renderFiltros();
        renderGrade();
      });
      container.appendChild(btn);
    });
  }

  function renderFiltros() {
    popularChips(filtrosEl);
    var fg = document.getElementById("filtros-galeria");
    if (fg) popularChips(fg);
    buscaWrap.hidden = figurinhas.length < 6;
  }

  function aplicarFiltroGrade() {
    var base = filtroExplorar ? filtrarLista(figurinhas, filtroExplorar) : figurinhas.filter(function (f) {
      if (filtroChipGaleria === "especiais" && !ehPremiada(f)) return false;
      if (filtroChipGaleria.indexOf("bioma:") === 0) {
        var b = f.local && f.local.bioma ? String(f.local.bioma).trim() : "";
        if (b !== filtroChipGaleria.slice(6)) return false;
      }
      return true;
    });
    if (termoGrade.trim()) base = filtrarLista(base, { tipo: "texto", valor: termoGrade });
    filtradas = base;
  }

  function renderCartaoPreview(it, num) {
    var card = el("article", "figurinha" + (it.especial ? " especial" : ""));
    var wrap = el("div", "foto-wrap");
    var img = el("img"); img.src = it.thumb || it.src; img.alt = it.comum; wrap.appendChild(img);
    var badges = el("div", "badges-card");
    badges.appendChild(el("span", it.origem === "personalizada" ? "selo-capa" : "selo-num", it.origem === "personalizada" ? "Capa" : fmtNumero(num)));
    if (it.selo && it.origem !== "personalizada") badges.appendChild(el("span", "selo-especial", it.selo));
    wrap.appendChild(badges);
    var leg = el("div", "legenda");
    leg.appendChild(el("p", "comum", it.comum));
    if (it.sci) leg.appendChild(el("p", "cientifico", it.sci));
    if (it.local) leg.appendChild(el("p", "meta", it.local));
    card.appendChild(wrap);
    card.appendChild(leg);
    return card;
  }

  function renderGrade() {
    grade.innerHTML = "";
    btnSlideshow.hidden = figurinhas.length === 0;
    if (filtroExplorar && visaoAtual === "grade") {
      breadcrumbGrade.hidden = false;
      breadcrumbGrade.innerHTML = "";
      var b1 = el("button", "", "Capa"); b1.type = "button"; b1.addEventListener("click", function () { definirVisao("capa"); }); breadcrumbGrade.appendChild(b1);
      breadcrumbGrade.appendChild(el("span", "bc-sep", "›"));
      var b2 = el("button", "", "Explorar"); b2.type = "button"; b2.addEventListener("click", function () { subVisaoExp = "hub"; definirVisao("explorar", { forcar: true }); }); breadcrumbGrade.appendChild(b2);
      if (filtroExplorar.origemCard) {
        breadcrumbGrade.appendChild(el("span", "bc-sep", "›"));
        var b3 = el("button", "", dadosDrilldown(filtroExplorar.origemCard).titulo); b3.type = "button"; b3.addEventListener("click", function () { subVisaoExp = "drill"; cardDrill = filtroExplorar.origemCard; definirVisao("explorar", { forcar: true }); }); breadcrumbGrade.appendChild(b3);
      }
      breadcrumbGrade.appendChild(el("span", "bc-sep", "›"));
      var ba = el("span", "bc-atual", filtroExplorar.rotulo || "Resultado"); ba.setAttribute("aria-current", "page"); breadcrumbGrade.appendChild(ba);

      filtroChip.hidden = false;
      filtroChip.innerHTML = "";
      filtroChip.appendChild(document.createTextNode(filtroExplorar.rotulo || "Filtro"));
      var bx = el("button", "", "✕"); bx.type = "button"; bx.setAttribute("aria-label", "Remover filtro");
      bx.addEventListener("click", function () {
        filtroExplorar = null;
        if (estiloAtual === "galeria") definirVisao("capa");
        else definirVisao("explorar", { forcar: true });
      });
      filtroChip.appendChild(bx);
    } else {
      breadcrumbGrade.hidden = true;
      filtroChip.hidden = true;
    }

    if (figurinhas.length === 0) {
      contador.textContent = "0 figurinhas";
      carregarMaisWrap.hidden = true;
      if (estiloAtual === "galeria") {
        vazio.hidden = true;
        semRes.hidden = true;
        var user = listaFotosUsuario();
        var previews = user.length ? user.slice(0, 4) : [];
        ["sabia", "papagaio", "tucano", "gralha"].forEach(function (k) { if (previews.length < 4) previews.push(itemPadrao(k)); });
        previews.forEach(function (it, i) { grade.appendChild(renderCartaoPreview(it, i + 1)); });
        grade.appendChild(criarVazia(1, "Faltante neste capítulo"));
      } else {
        vazio.hidden = false;
        semRes.hidden = true;
      }
      return;
    }

    aplicarFiltroGrade();
    contador.textContent = plural(filtradas.length, "figurinha", "figurinhas");
    anunciar(plural(filtradas.length, "figurinha exibida", "figurinhas exibidas") + ".");
    vazio.hidden = true;
    semRes.hidden = filtradas.length > 0;

    var visiveis = filtradas.slice(0, limiteGrade);
    visiveis.forEach(function (f, iVis) {
      var card = el("button", "figurinha" + (ehPremiada(f) ? " especial" : ""));
      card.type = "button";
      card.addEventListener("click", function () { abrirModalLista(filtradas, iVis); });
      var wrap = el("div", "foto-wrap");
      var img = el("img"); img.src = f.thumb || f.hd; img.loading = "lazy"; img.decoding = "async"; img.alt = f.nome_comum || f.nome_cientifico || "Ave"; wrap.appendChild(img);
      var badges = el("div", "badges-card");
      badges.appendChild(el("span", "selo-num", fmtNumero(f.numero)));
      var dirB = el("span", "badges-dir");
      var rot = rotuloSeloCurto(f);
      if (rot) {
        var extra = (f.selos || []).length > 1 ? " +" + ((f.selos || []).length - 1) : "";
        dirB.appendChild(el("span", "selo-especial", rot + extra));
      }
      if (f.local && f.local.precisao_gps === "exata") dirB.appendChild(el("span", "selo-gps", "GPS"));
      badges.appendChild(dirB);
      wrap.appendChild(badges);
      var leg = el("div", "legenda");
      leg.appendChild(el("p", "comum", f.nome_comum || rotuloCientifico(f) || "Espécie"));
      if (f.nome_cientifico) leg.appendChild(el("p", "cientifico", rotuloCientifico(f)));
      var loc = fmtLocal(f.local);
      if (loc) leg.appendChild(el("p", "meta", loc));
      card.appendChild(wrap); card.appendChild(leg);
      grade.appendChild(card);
    });

    carregarMaisWrap.hidden = filtradas.length <= limiteGrade;
    if (!filtroExplorar && filtroChipGaleria === "todas" && !termoGrade.trim() && filtradas.length <= limiteGrade) {
      var slot = criarVazia(proximoNumero(), estiloAtual === "galeria" ? "Faltante neste capítulo" : "Próxima figurinha da coleção");
      slot.className = "cartao-vazio";
      grade.appendChild(slot);
    }
  }

  function abrirModalLista(lista, idx) {
    if (!lista || !lista.length) return;
    if (modal.hidden) ultimoFoco = document.activeElement;
    indiceModalLista = lista;
    indiceAtual = (idx + lista.length) % lista.length;
    var f = lista[indiceAtual];
    modalImg.src = f.hd || f.thumb;
    modalImg.alt = f.nome_comum || f.nome_cientifico || "Ave";
    modalNumero.textContent = "Figurinha " + fmtNumero(f.numero);

    modalSelos.innerHTML = "";
    var todosSelos = (f.selos || []).slice();
    if (f.favorita && todosSelos.indexOf("Favorita") < 0) todosSelos.push("Favorita");
    if (todosSelos.length) {
      todosSelos.forEach(function (s) { modalSelos.appendChild(el("span", "selo-especial", s)); });
      modalSelos.hidden = false;
    } else modalSelos.hidden = true;

    modalNome.textContent = f.nome_comum || rotuloCientifico(f) || "Espécie";
    modalCientifico.textContent = rotuloCientifico(f);

    var tax = [];
    if (f.ordem) tax.push("Ordem: " + f.ordem);
    if (f.familia) tax.push("Família: " + f.familia);
    if (f.genero) tax.push("Gênero: " + f.genero);
    if (tax.length) { modalTaxonomia.textContent = tax.join(" · "); modalTaxonomia.hidden = false; } else modalTaxonomia.hidden = true;

    var det = [];
    var loc = fmtLocal(f.local);
    if (loc) det.push(loc);
    if (f.data_foto) det.push("Data: " + fmtData(f.data_foto));
    modalDetalhes.textContent = det.join(" · ");

    var consPartes = [];
    var c = f.conservacao || {};
    if (c.mma_texto) consPartes.push("MMA: " + c.mma_texto);
    if (c.iucn_texto) consPartes.push("IUCN: " + c.iucn_texto);
    if (c.cites_raw) consPartes.push("CITES: " + c.cites_raw);
    if (consPartes.length) { modalConservacao.textContent = consPartes.join(" · "); modalConservacao.hidden = false; } else modalConservacao.hidden = true;

    if (f.local && f.local.precisao_gps === "exata" && typeof f.local.latitude === "number" && typeof f.local.longitude === "number") {
      modalMapaLink.href = "https://www.openstreetmap.org/?mlat=" + f.local.latitude + "&mlon=" + f.local.longitude + "#map=13/" + f.local.latitude + "/" + f.local.longitude;
      modalMapaLink.hidden = false;
    } else {
      modalMapaLink.hidden = true;
    }

    if (f.nota) { modalNota.textContent = f.nota; modalNota.hidden = false; } else modalNota.hidden = true;
    modal.hidden = false;
  }

  function fecharModal() { modal.hidden = true; if (ultimoFoco && ultimoFoco.focus) ultimoFoco.focus(); }

  function montarSlides(lista) {
    if (lista && lista.length) {
      return lista.map(function (f) { return { src: f.hd || f.thumb, num: fmtNumero(f.numero), nome: f.nome_comum || f.nome_cientifico || "Espécie", sci: rotuloCientifico(f), local: fmtLocal(f.local) }; });
    }
    var user = listaFotosUsuario();
    var out = user.map(function (u) { return { src: u.src, num: "Capa", nome: u.comum, sci: u.sci, local: "" }; });
    ["papagaio", "tucano", "gralha", "saira", "sabia"].forEach(function (k) { var a = AVES_PADRAO[k]; out.push({ src: a.src, num: "Prévia", nome: a.comum, sci: a.sci, local: a.local }); });
    return out;
  }

  function atualizarSlide() {
    if (!slidesLista.length) return;
    indiceApres = (indiceApres + slidesLista.length) % slidesLista.length;
    var s = slidesLista[indiceApres];
    apresImg.src = s.src; apresImg.alt = s.nome;
    apresNum.textContent = s.num; apresNome.textContent = s.nome; apresSci.textContent = s.sci; apresLocal.textContent = s.local;
    apresContador.textContent = (indiceApres + 1) + " / " + slidesLista.length;
  }
  function pararTimerSlide() { if (timerSlide) { clearInterval(timerSlide); timerSlide = null; } apresPausa.textContent = "Reproduzir"; }
  function iniciarTimerSlide() { pararTimerSlide(); timerSlide = setInterval(function () { indiceApres += 1; atualizarSlide(); }, 6000); apresPausa.textContent = "Pausar"; }
  function abrirApresentacao(idx, lista) {
    ultimoFoco = document.activeElement;
    fecharMenuCapa(false);
    modal.hidden = true;
    slidesLista = montarSlides(lista);
    indiceApres = idx || 0;
    atualizarSlide();
    apres.hidden = false;
    iniciarTimerSlide();
    if (apresPausa.focus) apresPausa.focus();
  }
  function fecharApresentacao() { pararTimerSlide(); apres.hidden = true; if (ultimoFoco && ultimoFoco.focus) ultimoFoco.focus(); }

  btnVoltarCapa.addEventListener("click", function () { definirVisao("capa"); });
  btnVoltarExplorar.addEventListener("click", function () { subVisaoExp = "hub"; definirVisao("explorar", { forcar: true }); });
  btnIrExplorarGrade.addEventListener("click", function () { subVisaoExp = "hub"; definirVisao("explorar", { forcar: true }); });
  btnCarregarMais.addEventListener("click", function () { limiteGrade += LOTE_GRADE; renderGrade(); });
  document.getElementById("btn-fechar").addEventListener("click", fecharModal);
  document.querySelector(".modal-fundo").addEventListener("click", fecharModal);
  document.getElementById("btn-ant").addEventListener("click", function () { abrirModalLista(indiceModalLista, indiceAtual - 1); });
  document.getElementById("btn-prox").addEventListener("click", function () { abrirModalLista(indiceModalLista, indiceAtual + 1); });
  btnSlideshow.addEventListener("click", function () { abrirApresentacao(0, filtradas.length ? filtradas : figurinhas); });
  campoBuscaGrade.addEventListener("input", function () { termoGrade = campoBuscaGrade.value || ""; limiteGrade = LOTE_GRADE; renderGrade(); });
  document.getElementById("apres-fechar").addEventListener("click", fecharApresentacao);
  document.getElementById("apres-ant").addEventListener("click", function () { indiceApres -= 1; atualizarSlide(); if (timerSlide) iniciarTimerSlide(); });
  document.getElementById("apres-prox").addEventListener("click", function () { indiceApres += 1; atualizarSlide(); if (timerSlide) iniciarTimerSlide(); });
  apresPausa.addEventListener("click", function () { if (timerSlide) pararTimerSlide(); else iniciarTimerSlide(); });

  document.addEventListener("click", function (ev) {
    if (!menuCapa.hidden && !menuCapa.contains(ev.target) && !ev.target.closest(".btn-capa-topo")) fecharMenuCapa(false);
  });
  document.addEventListener("keydown", function (ev) {
    if (!menuCapa.hidden && ev.key === "Escape") { fecharMenuCapa(true); return; }
    if (!apres.hidden) {
      if (ev.key === "Escape") fecharApresentacao();
      else if (ev.key === "ArrowLeft") { indiceApres -= 1; atualizarSlide(); }
      else if (ev.key === "ArrowRight") { indiceApres += 1; atualizarSlide(); }
      else if (ev.key === " ") { ev.preventDefault(); if (timerSlide) pararTimerSlide(); else iniciarTimerSlide(); }
      return;
    }
    if (!modal.hidden) {
      if (ev.key === "Escape") fecharModal();
      else if (ev.key === "ArrowLeft") abrirModalLista(indiceModalLista, indiceAtual - 1);
      else if (ev.key === "ArrowRight") abrirModalLista(indiceModalLista, indiceAtual + 1);
      return;
    }
    if (ev.key === "/" && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      var ae = document.activeElement;
      var tag = ae ? ae.tagName : "";
      if (tag !== "INPUT" && tag !== "TEXTAREA" && tag !== "SELECT" && !(ae && ae.isContentEditable)) {
        ev.preventDefault();
        if (visaoAtual === "taxonomia") {
          var bt = document.getElementById("tax-busca");
          if (bt && bt.focus) bt.focus();
          return;
        }
        if (visaoAtual === "familia") {
          var bf = document.getElementById("fam-busca");
          if (bf && bf.focus) { bf.focus(); return; }
        }
        if (visaoAtual !== "explorar") { subVisaoExp = "hub"; definirVisao("explorar", { forcar: true, semFoco: true }); }
        var bi = document.getElementById("exp-busca");
        if (bi && bi.focus) bi.focus();
      }
    }
  });

  window.addEventListener("hashchange", function () {
    var rota = parsearHash(window.location.hash);
    if (rota.visao === visaoAtual && (rota.visao !== "familia" || rota.familia === familiaAtual)) return;
    if (rota.visao === "familia") {
      generoFiltroFam = "todos";
      termoFam = "";
    }
    definirVisao(rota.visao, { familia: rota.familia, viaHash: true, forcar: true, semHash: true });
  });

  initTema();
  var modoSalvo = storageGet("ibirder_stamps_cards");
  if (modoSalvo === "p1" || modoSalvo === "p2") modoCards = modoSalvo;
  var brSalvo = storageGet("ibirder_stamps_somente_brasil");
  if (brSalvo === "0") somenteBrasilTax = false;
  estiloAtual = resolverCapaInicial(document.documentElement.getAttribute("data-capa") || "mosaico");
  var rotaIni = parsearHash(window.location.hash);
  visaoAtual = rotaIni.visao;
  if (rotaIni.visao === "familia") familiaAtual = rotaIni.familia;
  document.documentElement.setAttribute("data-visao", visaoAtual);
  renderCapa();
  if (visaoAtual === "explorar") renderExplorar();
  else if (visaoAtual === "taxonomia") renderTaxonomia();
  else if (visaoAtual === "familia") renderFamilia();
  renderFiltros();
  renderGrade();

  var versao = document.documentElement.getAttribute("data-versao") || "";
  fetch("dados/album.json" + (versao ? ("?v=" + encodeURIComponent(versao)) : ""), { cache: "no-store" })
    .then(function (r) { return r.json(); })
    .then(function (dados) {
      dadosAlbum = dados || dadosAlbum;
      dadosAlbum.titulo = dados.titulo || capaEl.getAttribute("data-titulo") || "Meu álbum de aves";
      dadosAlbum.autor = dados.autor !== undefined ? dados.autor : (capaEl.getAttribute("data-autor") || "");
      figurinhas = (Array.isArray(dados.figurinhas) ? dados.figurinhas : []).map(normalizarFigurinha);
      indiceBusca = construirIndice();
      estiloAtual = resolverCapaInicial((dados.capa && dados.capa.estilo) ? dados.capa.estilo : "mosaico");
      renderCapa();
      if (visaoAtual === "explorar") renderExplorar();
      else if (visaoAtual === "taxonomia") renderTaxonomia();
      else if (visaoAtual === "familia") renderFamilia();
      renderFiltros();
      renderGrade();
    })
    .catch(function () {
      if (estiloAtual !== "galeria" && visaoAtual === "grade") vazio.hidden = false;
    });
})();
"""


def montar_manifest(titulo: str) -> str:
    """Gera o manifest.webmanifest básico para instalação como atalho/PWA."""
    return json.dumps(
        {
            "name": titulo or "iBirder Stamps",
            "short_name": "Stamps",
            "start_url": ".",
            "display": "standalone",
            "background_color": "#F4F6F5",
            "theme_color": "#0F766E",
        },
        ensure_ascii=False,
        indent=2,
    )

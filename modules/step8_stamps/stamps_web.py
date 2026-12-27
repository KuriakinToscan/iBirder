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
embarcadas em ``assets/capas/`` e substituição opcional por 1–3 fotos próprias ou figurinhas):
  - ``mosaico`` (alias ``m2``): Mosaico de figurinhas (padrão)
  - ``caderno`` (alias ``m1``): Caderno de campo
  - ``vitrine`` (alias ``m3``): Vitrine fotográfica
  - ``colecionador`` (alias ``m4``): Capa de colecionador
  - ``galeria`` (alias ``m5``): Galeria limpa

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

  <main id="catalogo" class="catalogo" aria-label="Figurinhas do álbum">
    <header id="album-barra-topo" class="album-barra-topo">
      <div id="album-marca-slot"></div>
      <div class="album-acoes-barra">
        <button id="btn-voltar-capa" type="button" class="btn btn-fantasma btn-voltar-capa">← Voltar à capa</button>
        <div id="album-controles-slot"></div>
      </div>
    </header>

    <div id="catalogo-cabecalho" class="catalogo-topo">
      <div class="catalogo-titulo-wrap">
        <h2 class="catalogo-titulo">Álbum de figurinhas</h2>
        <span id="contador" class="contador" aria-live="polite">0 figurinhas</span>
      </div>
      <div class="catalogo-acoes">
        <button id="btn-slideshow" type="button" class="btn btn-secundario btn-compacto" hidden>Apresentação</button>
      </div>
    </div>

    <div id="barra-filtros-externa" class="barra-filtros">
      <nav id="filtros" class="capitulos" aria-label="Capítulos e filtros do álbum"></nav>
      <div id="busca-wrap" class="busca-wrap" hidden>
        <input id="campo-busca" type="search" placeholder="Buscar espécie ou bioma..." aria-label="Buscar figurinha por espécie ou bioma">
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

    <p id="sem-resultados" class="sem-resultados" hidden>Nenhuma figurinha encontrada para este filtro.</p>
  </main>

  <div id="menu-capa" class="menu-capa" role="menu" aria-label="Escolher estilo da capa" hidden></div>

  <div id="modal" class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-nome" hidden>
    <div class="modal-fundo" data-fechar="1"></div>
    <div class="modal-cartao">
      <button id="btn-fechar" type="button" class="btn-fechar" aria-label="Fechar detalhes">✕</button>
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
    <span>{titulo_esc} · Privacidade ativa (sem GPS)</span>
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
  --border: #D2DAD6;
  --border-subtle: #E3E9E6;
  --text: #111827;
  --text-sec: #4B5563;
  --text-muted: #5F6872;
  --teal: #0F766E;
  --teal-hover: #0B5E58;
  --teal-soft: #E1F2EF;
  --on-teal: #FFFFFF;
  --focus: #0F766E;
  --focus-on-primary: #111827;
  --special-bg: #FEF3C7;
  --special-text: #854D0E;
  --special-border: #D97706;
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
    --border-subtle: #22312E;
    --text: #E5EDEB;
    --text-sec: #9DB0AC;
    --text-muted: #8FA4A0;
    --teal: #3BB8A8;
    --teal-hover: #53C8B9;
    --teal-soft: #1B3330;
    --on-teal: #081210;
    --focus: #6EE7D8;
    --focus-on-primary: #FFFFFF;
    --special-bg: #362808;
    --special-text: #FCD34D;
    --special-border: #D99A2B;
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
  --border-subtle: #22312E;
  --text: #E5EDEB;
  --text-sec: #9DB0AC;
  --text-muted: #8FA4A0;
  --teal: #3BB8A8;
  --teal-hover: #53C8B9;
  --teal-soft: #1B3330;
  --on-teal: #081210;
  --focus: #6EE7D8;
  --focus-on-primary: #FFFFFF;
  --special-bg: #362808;
  --special-text: #FCD34D;
  --special-border: #D99A2B;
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

/* Controle de visibilidade Capa x Álbum */
:root[data-visao="capa"]:not([data-capa="galeria"]) #catalogo,
:root[data-visao="capa"]:not([data-capa="galeria"]) #rodape-global {
  display: none;
}
:root[data-visao="album"]:not([data-capa="galeria"]) #capa {
  display: none;
}
:root[data-capa="galeria"] #album-barra-topo,
:root[data-capa="galeria"] #catalogo-cabecalho,
:root[data-capa="galeria"] #barra-filtros-externa {
  display: none;
}
:root[data-capa="galeria"] #rodape-global {
  display: none;
}

/* Troca de logo conforme o modo (claro/escuro) — :root vence .marca-logo/.logo-vert/.vazia-simbolo */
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
  min-height: 46px;
  padding: 0 22px;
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
.btn-compacto { min-height: 38px; padding: 0 14px; font-size: 14px; }
.btn-primario { background: var(--teal); color: var(--on-teal); }
.btn-primario:hover { background: var(--teal-hover); }
.btn-secundario { background: var(--surface); color: var(--text); border-color: var(--border); }
.btn-secundario:hover { background: var(--surface-alt); border-color: var(--text-sec); }
.btn-fantasma {
  background: transparent;
  color: var(--text-sec);
  border-color: var(--border);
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
  background: rgba(17, 24, 39, 0.76);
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
.vitrine-fundo {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 66% 30%;
  z-index: 0;
}
.vitrine-scrim {
  position: absolute;
  inset: 0;
  z-index: 1;
  background:
    linear-gradient(180deg, rgba(8, 14, 13, 0.56) 0%, rgba(8, 14, 13, 0.0) 26%),
    linear-gradient(90deg, rgba(8, 14, 13, 0.84) 0%, rgba(8, 14, 13, 0.58) 38%, rgba(8, 14, 13, 0.08) 68%, rgba(8, 14, 13, 0.0) 100%),
    linear-gradient(0deg, rgba(8, 14, 13, 0.88) 0%, rgba(8, 14, 13, 0.36) 40%, rgba(8, 14, 13, 0.0) 70%);
}
:root[data-tema="claro"] .vitrine-scrim {
  background:
    linear-gradient(180deg, rgba(12, 22, 20, 0.52) 0%, rgba(12, 22, 20, 0.0) 26%),
    linear-gradient(90deg, rgba(12, 22, 20, 0.78) 0%, rgba(12, 22, 20, 0.50) 38%, rgba(12, 22, 20, 0.04) 68%, rgba(12, 22, 20, 0.0) 100%),
    linear-gradient(0deg, rgba(12, 22, 20, 0.82) 0%, rgba(12, 22, 20, 0.28) 40%, rgba(12, 22, 20, 0.0) 70%);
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
   m5 — GALERIA LIMPA (EXATA a m5_galeria_limpa.html)
   ================================================================== */
.capa-galeria {
  max-width: 1520px;
  width: 100%;
  margin: 0 auto;
  padding: clamp(18px, 2.4vw, 32px) clamp(18px, 4vw, 64px) 0;
}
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
.galeria-direita { display: flex; align-items: center; gap: 16px; }
.galeria-mini-capa { margin: 0; width: 120px; background: var(--surface-alt); border: 1px solid var(--border-subtle); border-radius: 10px; padding: 4px; }
.galeria-mini-capa img { width: 100%; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 7px; }
.capitulos {
  display: flex;
  align-items: center;
  gap: 8px;
  overflow-x: auto;
  padding-top: 14px;
  border-top: 1px solid var(--border-subtle);
  scrollbar-width: none;
}
.capitulos::-webkit-scrollbar { display: none; }
.aba {
  border: 1px solid var(--border-subtle);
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
.aba:hover { color: var(--text); border-color: var(--border); }
.aba.ativa { background: var(--teal-soft); border-color: var(--teal); color: var(--teal); }

/* ==================================================================
   CATÁLOGO / GRADE DE FIGURINHAS
   ================================================================== */
.catalogo {
  flex: 1;
  width: 100%;
  max-width: 1520px;
  margin: 0 auto;
  padding: clamp(20px, 2.6vw, 32px) clamp(18px, 4vw, 64px) 48px;
}
.album-barra-topo {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 18px;
  margin-bottom: 22px;
  border-bottom: 1px solid var(--border-subtle);
}
.album-acoes-barra { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.catalogo-topo { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 16px; }
.catalogo-titulo-wrap { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.catalogo-titulo { margin: 0; font-size: clamp(22px, 2.2vw, 28px); font-weight: 700; letter-spacing: -0.015em; }
.contador { font-size: 13px; font-weight: 600; background: var(--teal-soft); color: var(--teal); padding: 5px 12px; border-radius: 999px; }
.barra-filtros { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 20px; padding-bottom: 14px; border-bottom: 1px solid var(--border-subtle); }
.barra-filtros .capitulos { padding-top: 0; border-top: none; }
.busca-wrap { flex: 0 1 260px; min-width: 190px; }
.busca-wrap input { width: 100%; min-height: 38px; padding: 0 14px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface); font-size: 14px; color: var(--text); }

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
.badges-card { position: absolute; inset: 8px 8px auto 8px; display: flex; justify-content: space-between; align-items: center; gap: 6px; }
.legenda { padding: 0 4px; }
.legenda .comum { margin: 0; font-size: 14px; font-weight: 700; color: var(--text); line-height: 1.25; }
.legenda .cientifico { margin: 2px 0 0; font-size: 12px; font-style: italic; color: var(--text-sec); }
.legenda .meta { margin: 6px 0 0; font-size: 12px; color: var(--text-muted); }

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

/* ==================================================================
   POPOVER DE ESCOLHA DE CAPA
   ================================================================== */
.menu-capa {
  position: fixed;
  z-index: 60;
  width: min(310px, calc(100vw - 24px));
  background: var(--surface);
  border: 1px solid var(--border);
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

/* ==================================================================
   MODAL HD E APRESENTAÇÃO TV
   ================================================================== */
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
  grid-template-columns: minmax(0, 2fr) minmax(250px, 1fr);
  box-shadow: 0 28px 70px -20px rgba(0, 0, 0, 0.65);
}
.modal-imagem-wrap { background: #0A1110; display: grid; place-items: center; min-height: 280px; }
.modal-imagem-wrap img { max-width: 100%; max-height: 82vh; object-fit: contain; }
.modal-info { padding: 24px; display: flex; flex-direction: column; gap: 10px; }
.modal-info h2 { margin: 0; font-size: 22px; line-height: 1.2; }
.modal-info .cientifico { color: var(--text-sec); margin: 0; }
.detalhes, .nota { margin: 0; font-size: 14px; line-height: 1.5; color: var(--text-sec); }
.numero { font-size: 13px; font-weight: 700; color: var(--teal); font-variant-numeric: tabular-nums; }
.badge-especial { align-self: flex-start; background: var(--special-bg); color: var(--special-text); font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 999px; }
.modal-nav { margin-top: auto; display: flex; gap: 8px; padding-top: 14px; }
.btn-fechar { position: absolute; top: 12px; right: 12px; z-index: 2; width: 36px; height: 36px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface); color: var(--text); cursor: pointer; display: grid; place-items: center; font-size: 15px; }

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
   RESPONSIVIDADE — Smart TV (>= 1700px)
   ================================================================== */
@media (min-width: 1700px) {
  .marca-logo, .caderno-topo .marca-logo { width: 224px; }
  .vitrine-topo .marca-logo { width: 230px; }
  .marca-modulo { font-size: 18px; }
  .btn { min-height: 58px; padding: 0 30px; font-size: 19px; }
  .btn-fantasma, .btn-compacto { min-height: 48px; padding: 0 20px; font-size: 17px; }
  .caderno-pagina { padding: 60px 96px; }
  .caderno-desc, .caderno-metricas { font-size: 19px; }
  .caderno-legenda-texto { font-size: 16px; }
  .capa-mosaico { max-width: 1920px; padding: 58px 96px; }
  .mosaico-grade { max-width: 780px; gap: 22px; }
  .progresso-linha { height: 10px; }
  .progresso-topo { font-size: 18px; }
  .progresso-extra, .mosaico-rodape, .caderno-rodape { font-size: 16px; }
  .fig-m2-nome { font-size: 18px; }
  .fig-m2-sci { font-size: 15px; }
  .selo-num, .selo-especial, .selo-capa { font-size: 14px; padding: 4px 12px; }
  .vazia-num { font-size: 18px; }
  .vazia-texto { font-size: 15px; }
  .vitrine-camada { padding: 68px 96px 86px; }
  .vitrine-sub-topo { font-size: 18px; }
  .vitrine-resumo { font-size: 20px; }
  .vitrine-credito { font-size: 17px; }
  .colec-barra-topo, .livro { max-width: 1280px; }
  .livro { padding: 52px 72px; gap: 28px; }
  .logo-vert { width: 168px; }
  .logo-stamps { font-size: 16px; }
  .linha-edicao { font-size: 16px; max-width: 720px; }
  .painel-ave figcaption { font-size: 14px; }
  .capa-galeria { max-width: 1920px; padding: 48px 96px 0; }
  .catalogo { max-width: 1920px; padding: 28px 96px 64px; }
  .aba { font-size: 17px; padding: 10px 20px; }
  .galeria-sub, .progresso-compacto { font-size: 17px; }
  .legenda .comum { font-size: 18px; }
  .legenda .cientifico, .legenda .meta { font-size: 15px; }
  .grade { gap: 24px; }
}

/* ==================================================================
   RESPONSIVIDADE — Tablet e Mobile
   ================================================================== */
@media (max-width: 1180px) {
  .grade, :root[data-capa="galeria"] .grade { grid-template-columns: repeat(3, minmax(0, 1fr)); }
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
  .marca-wrap { gap: 12px; }
  .marca-logo, .caderno-topo .marca-logo, .vitrine-topo .marca-logo { width: 162px; }
  .marca-divisor { height: 20px; }
  .marca-modulo { font-size: 13px; }
  .capa-galeria { padding: 14px 14px 0; }
  .faixa-capa { padding: 16px 14px 14px; gap: 14px; }
  .galeria-miolo { align-items: stretch; gap: 14px; }
  .galeria-mini-capa { display: none; }
  .catalogo { padding: 16px 14px 32px; }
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
  .btn-capa-topo { min-height: 36px; padding: 0 8px; gap: 4px; font-size: 12px; }
  .btn-tema-topo { width: 36px; min-height: 36px; padding: 0; }
  .capa-galeria { padding: 10px 8px 0; }
  .faixa-capa { padding: 12px 10px; }
  .faixa-capa .topo { gap: 6px; }
  .faixa-capa .marca-modulo { font-size: 12px; }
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
  var METAS = [10, 25, 50, 100, 250, 500, 1000, 1759];
  var AVES_PADRAO = {
    papagaio: { src: "assets/capas/papagaio.webp", comum: "Papagaio-de-peito-roxo", sci: "Amazona vinacea", local: "Mata Atlântica", especial: true, selo: "Especial" },
    tucano:   { src: "assets/capas/tucano.webp",   comum: "Tucano-de-bico-verde",   sci: "Ramphastos dicolorus", local: "Mata Atlântica", especial: false, selo: "" },
    gralha:   { src: "assets/capas/gralha.webp",   comum: "Gralha-azul",            sci: "Cyanocorax caeruleus", local: "Mata Atlântica", especial: false, selo: "" },
    saira:    { src: "assets/capas/saira.webp",    comum: "Saíra-sete-cores",       sci: "Tangara seledon", local: "Mata Atlântica", especial: false, selo: "" },
    sabia:    { src: "assets/capas/sabia.webp",    comum: "Sabiá-laranjeira",       sci: "Turdus rufiventris", local: "Mata Atlântica", especial: false, selo: "" }
  };
  var ICONE_LUA = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3a7 7 0 0 0 9.79 9.79z"/></svg>';
  var ICONE_SOL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"/></svg>';
  var ICONE_CAPA = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="8" height="8" rx="1.5"/><rect x="13" y="3" width="8" height="8" rx="1.5"/><rect x="3" y="13" width="18" height="8" rx="1.5"/></svg>';

  var capaEl = document.getElementById("capa");
  var grade = document.getElementById("grade");
  var vazio = document.getElementById("estado-vazio");
  var semRes = document.getElementById("sem-resultados");
  var filtrosEl = document.getElementById("filtros");
  var buscaWrap = document.getElementById("busca-wrap");
  var campoBusca = document.getElementById("campo-busca");
  var contador = document.getElementById("contador");
  var btnSlideshow = document.getElementById("btn-slideshow");
  var btnVoltarCapa = document.getElementById("btn-voltar-capa");
  var albumMarcaSlot = document.getElementById("album-marca-slot");
  var albumControlesSlot = document.getElementById("album-controles-slot");
  var menuCapa = document.getElementById("menu-capa");

  var modal = document.getElementById("modal");
  var modalImg = document.getElementById("modal-img");
  var modalNumero = document.getElementById("modal-numero");
  var modalSelo = document.getElementById("modal-selo");
  var modalNome = document.getElementById("modal-nome");
  var modalCientifico = document.getElementById("modal-cientifico");
  var modalDetalhes = document.getElementById("modal-detalhes");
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
  var figurinhas = [];
  var filtradas = [];
  var filtroAtivo = "todas";
  var termoBusca = "";
  var estiloAtual = "mosaico";
  var estiloPadraoAlbum = "mosaico";
  var visaoAtual = "capa";
  var indiceAtual = -1;
  var indiceApres = 0;
  var timerSlide = null;
  var ultimoFoco = null;
  var ultimoBtnCapa = null;

  function normCapa(v) {
    var k = String(v || "").trim().toLowerCase();
    if (ALIAS_CAPA[k]) return ALIAS_CAPA[k];
    for (var i = 0; i < CAPAS.length; i++) if (CAPAS[i].id === k) return k;
    return "mosaico";
  }

  function storageGet(k) { try { return window.localStorage.getItem(k); } catch (_e) { return null; } }
  function storageSet(k, v) { try { window.localStorage.setItem(k, v); } catch (_e) {} }
  function storageDel(k) { try { window.localStorage.removeItem(k); } catch (_e) {} }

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
      btns[i].innerHTML = '<span class="btn-icone">' + (escuro ? ICONE_SOL : ICONE_LUA) + '</span><span class="btn-tema-texto">' + rotulo + "</span>";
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

  function rotuloEspecial(f) {
    if (!f || !f.especial) return "";
    var m = String(f.motivo_especial || "").toLowerCase();
    if (m.indexOf("ameaçada") >= 0 || m.indexOf("ameacada") >= 0 || m.indexOf("cites") >= 0) return "Ameaçada";
    if (m.indexOf("endêmic") >= 0 || m.indexOf("endemic") >= 0) return "Endêmica";
    return "Especial";
  }

  function calcularMetricas() {
    var especies = {}, biomas = {}, especiais = 0;
    figurinhas.forEach(function (f) {
      var chave = String(f.nome_cientifico || f.id || "").trim().toLowerCase();
      if (chave) especies[chave] = true;
      var bioma = f.local && f.local.bioma ? String(f.local.bioma).trim() : "";
      if (bioma) biomas[bioma] = true;
      if (f.especial) especiais += 1;
    });
    var nEsp = Object.keys(especies).length;
    var nBio = Object.keys(biomas).length;
    var meta = METAS[METAS.length - 1];
    for (var i = 0; i < METAS.length; i++) if (nEsp < METAS[i]) { meta = METAS[i]; break; }
    var pct = meta > 0 ? Math.min(100, Math.round((nEsp / meta) * 100)) : 0;
    return { totalFigurinhas: figurinhas.length, totalEspecies: nEsp, totalBiomas: nBio, totalEspeciais: especiais, meta: meta, pct: pct };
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
      return {
        origem: "personalizada",
        src: entry.foto_hd || entry.foto_thumb,
        thumb: entry.foto_thumb || entry.foto_hd,
        comum: legenda,
        sci: sub,
        local: "",
        selo: "Capa",
        badgeTipo: "capa",
        especial: false,
        figurinha: null
      };
    });
  }

  function fotoFigurinhaCapa() {
    var c = dadosAlbum.capa || {};
    if (c.foto_origem !== "figurinha" || !c.figurinha_id) return null;
    for (var i = 0; i < figurinhas.length; i++) {
      if (figurinhas[i].id === c.figurinha_id) {
        var fg = figurinhas[i];
        return {
          origem: "figurinha",
          src: fg.hd || fg.thumb,
          thumb: fg.thumb || fg.hd,
          numero: fg.numero,
          comum: fg.nome_comum || fg.nome_cientifico || "Espécie",
          sci: fg.nome_cientifico || "",
          local: fmtLocal(fg.local),
          selo: rotuloEspecial(fg),
          badgeTipo: "especial",
          especial: !!fg.especial,
          figurinha: fg
        };
      }
    }
    return null;
  }

  function itemDeFigurinha(fg) {
    return {
      origem: "figurinha",
      src: fg.thumb || fg.hd,
      hd: fg.hd || fg.thumb,
      numero: fg.numero,
      comum: fg.nome_comum || fg.nome_cientifico || "Espécie",
      sci: fg.nome_cientifico || "",
      local: fmtLocal(fg.local),
      selo: rotuloEspecial(fg),
      badgeTipo: "especial",
      especial: !!fg.especial,
      figurinha: fg
    };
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

  function definirVisao(visao) {
    visaoAtual = visao === "album" ? "album" : "capa";
    document.documentElement.setAttribute("data-visao", visaoAtual);
    if (visaoAtual === "album") {
      try { if (window.location.hash !== "#album") window.history.replaceState(null, "", "#album"); } catch (_e) {}
      renderFiltros();
      renderGrade();
      window.scrollTo(0, 0);
    } else {
      try { if (window.location.hash === "#album") window.history.replaceState(null, "", "#capa"); } catch (_e) {}
      window.scrollTo(0, 0);
    }
  }

  function criarMarca(variante) {
    var a = el("a", "marca-wrap");
    a.href = "#capa";
    a.setAttribute("aria-label", "iBirder Stamps");
    a.addEventListener("click", function (ev) {
      ev.preventDefault();
      if (estiloAtual !== "galeria") definirVisao("capa");
      else window.scrollTo(0, 0);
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

  function criarControlesTopo(classeExtra, incluirIds) {
    var wrap = el("div", "topo-controles");
    var btnCapa = el("button", "btn btn-fantasma btn-capa-topo" + (classeExtra ? " " + classeExtra : ""));
    btnCapa.type = "button";
    if (incluirIds) btnCapa.id = "btn-capa";
    btnCapa.setAttribute("aria-haspopup", "menu");
    btnCapa.setAttribute("aria-expanded", "false");
    btnCapa.setAttribute("aria-controls", "menu-capa");
    btnCapa.setAttribute("aria-label", "Trocar estilo da capa");
    btnCapa.innerHTML = '<span class="btn-icone">' + ICONE_CAPA + "</span><span>Capa</span>";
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
    btnAbrir.addEventListener("click", function () { definirVisao("album"); });
    acoes.appendChild(btnAbrir);

    var btnApres = el("button", "btn " + (classeSec || "btn-secundario"), rotuloApres || "Apresentação");
    btnApres.type = "button";
    btnApres.addEventListener("click", function () { abrirApresentacao(0); });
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

  function slidesAtivos() {
    if (figurinhas.length > 0) {
      return figurinhas.map(function (f) {
        return { src: f.hd || f.thumb, num: fmtNumero(f.numero), nome: f.nome_comum || f.nome_cientifico || "Espécie", sci: f.nome_cientifico || "", local: fmtLocal(f.local) };
      });
    }
    var user = listaFotosUsuario();
    var lista = user.map(function (u) { return { src: u.src, num: "Capa", nome: u.comum, sci: u.sci, local: "" }; });
    ["papagaio", "tucano", "gralha", "saira", "sabia"].forEach(function (k) {
      var a = AVES_PADRAO[k];
      lista.push({ src: a.src, num: "Prévia", nome: a.comum, sci: a.sci, local: a.local });
    });
    return lista;
  }

  /* -------------------------------- m1 Caderno de campo */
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
    ed.appendChild(el("p", "caderno-desc", "Registros fotográficos reunidos em páginas temáticas, sem coordenadas de GPS e com proteção para espécies ameaçadas."));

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
    rod.appendChild(el("span", "", "Privacidade ativa · Sem GPS"));
    page.appendChild(rod);
    sec.appendChild(page);
    return sec;
  }

  /* -------------------------------- m2 Mosaico de figurinhas */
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
    if (m.totalBiomas > 0) extras.push(m.totalBiomas + (m.totalBiomas === 1 ? " bioma registrado" : " biomas registrados"));
    if (m.totalEspeciais > 0) extras.push(m.totalEspeciais + (m.totalEspeciais === 1 ? " figurinha especial" : " figurinhas especiais"));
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
    while (slots.length < 3) {
      slots.push(itemPadrao(padroes[idxP % padroes.length]));
      idxP += 1;
    }

    slots.forEach(function (it) {
      var ehBotao = it.origem === "figurinha" && it.figurinha;
      var card = el(ehBotao ? "button" : "article", "fig-m2" + (it.especial ? " especial" : ""));
      if (ehBotao) {
        card.type = "button";
        card.addEventListener("click", function () { var i = figurinhas.indexOf(it.figurinha); if (i >= 0) abrirModal(i); });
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
    rod.appendChild(el("span", "", "Álbum de figurinhas · " + m.totalEspecies + (m.totalEspecies === 1 ? " espécie" : " espécies")));
    rod.appendChild(el("span", "", "Sem coordenadas de GPS"));
    sec.appendChild(rod);
    return sec;
  }

  /* -------------------------------- m3 Vitrine fotográfica (EXATA) */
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
    res.appendChild(document.createTextNode("Sem GPS"));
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

  /* -------------------------------- m4 Capa de colecionador (EXATA) */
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
    if (user.length === 1) {
      itens = [itemPadrao("tucano"), user[0], itemPadrao("saira")];
    } else if (user.length === 2) {
      itens = [user[0], user[1], itemPadrao("saira")];
    } else if (user.length >= 3) {
      itens = user.slice(0, 3);
    } else if (figCapa) {
      var outras = ordenadas.filter(function (f) { return f.id !== figCapa.figurinha.id; });
      itens = [outras[0] ? itemDeFigurinha(outras[0]) : itemPadrao("tucano"), figCapa, outras[1] ? itemDeFigurinha(outras[1]) : itemPadrao("saira")];
    } else {
      itens = [itemPadrao("tucano"), itemPadrao("papagaio"), itemPadrao("saira")];
    }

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
    rod.appendChild(el("span", "", "Edição Brasil · Sem GPS"));
    livro.appendChild(rod);

    sec.appendChild(livro);
    return sec;
  }

  /* -------------------------------- m5 Galeria limpa (EXATA) */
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
    pc.appendChild(el("span", "", "Sem GPS"));
    left.appendChild(pc);
    miolo.appendChild(left);

    var dir = el("div", "galeria-direita");
    var user = listaFotosUsuario();
    if (user.length) {
      var mini = el("figure", "galeria-mini-capa");
      var im = el("img"); im.src = user[0].thumb || user[0].src; im.alt = user[0].comum; mini.appendChild(im);
      dir.appendChild(mini);
    }
    var btnApres = el("button", "btn btn-primario", "Apresentação");
    btnApres.type = "button";
    btnApres.addEventListener("click", function () { abrirApresentacao(0); });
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

  function renderBarraAlbum() {
    albumMarcaSlot.innerHTML = "";
    albumMarcaSlot.appendChild(criarMarca());
    albumControlesSlot.innerHTML = "";
    albumControlesSlot.appendChild(criarControlesTopo("", false));
  }

  function renderCapa() {
    document.documentElement.setAttribute("data-capa", estiloAtual);
    if (estiloAtual === "galeria") document.documentElement.setAttribute("data-visao", "capa");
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
    renderCapa();
    renderFiltros();
    renderGrade();
    var btn = document.getElementById("btn-capa");
    if (btn && btn.focus) btn.focus();
  }

  function popularChips(container) {
    container.innerHTML = "";
    var opcoes = [];
    if (figurinhas.length > 0) {
      var biomas = {}, especiais = 0;
      figurinhas.forEach(function (f) {
        var b = f.local && f.local.bioma ? String(f.local.bioma).trim() : "";
        if (b) biomas[b] = (biomas[b] || 0) + 1;
        if (f.especial) especiais += 1;
      });
      opcoes.push({ id: "todas", rotulo: "Todas (" + figurinhas.length + ")" });
      Object.keys(biomas).sort().forEach(function (b) { opcoes.push({ id: "bioma:" + b, rotulo: b + " (" + biomas[b] + ")" }); });
      if (especiais > 0) opcoes.push({ id: "especiais", rotulo: "Especiais (" + especiais + ")" });
    } else {
      opcoes = [{ id: "todas", rotulo: "Todas" }, { id: "bioma:Mata Atlântica", rotulo: "Mata Atlântica" }, { id: "especiais", rotulo: "Especiais" }];
    }
    opcoes.forEach(function (op) {
      var btn = el("button", "aba" + (filtroAtivo === op.id ? " ativa" : ""), op.rotulo);
      btn.type = "button";
      btn.setAttribute("aria-pressed", filtroAtivo === op.id ? "true" : "false");
      btn.addEventListener("click", function () { filtroAtivo = op.id; renderFiltros(); renderGrade(); });
      container.appendChild(btn);
    });
  }

  function renderFiltros() {
    popularChips(filtrosEl);
    var fg = document.getElementById("filtros-galeria");
    if (fg) popularChips(fg);
    buscaWrap.hidden = figurinhas.length < 6;
  }

  function aplicarFiltro() {
    var q = termoBusca.trim().toLowerCase();
    filtradas = figurinhas.filter(function (f) {
      if (filtroAtivo === "especiais" && !f.especial) return false;
      if (filtroAtivo.indexOf("bioma:") === 0) {
        var b = f.local && f.local.bioma ? String(f.local.bioma).trim() : "";
        if (b !== filtroAtivo.slice(6)) return false;
      }
      if (q) {
        var pal = [f.nome_comum || "", f.nome_cientifico || "", f.familia || "", f.local ? (f.local.bioma || "") : "", f.local ? (f.local.estado || "") : ""].join(" ").toLowerCase();
        if (pal.indexOf(q) < 0) return false;
      }
      return true;
    });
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
    contador.textContent = figurinhas.length + (figurinhas.length === 1 ? " figurinha" : " figurinhas");
    btnSlideshow.hidden = figurinhas.length === 0;

    if (figurinhas.length === 0) {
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

    aplicarFiltro();
    vazio.hidden = true;
    semRes.hidden = filtradas.length > 0;
    filtradas.forEach(function (f) {
      var idxGlobal = figurinhas.indexOf(f);
      var card = el("button", "figurinha" + (f.especial ? " especial" : ""));
      card.type = "button";
      card.addEventListener("click", function () { abrirModal(idxGlobal); });
      var wrap = el("div", "foto-wrap");
      var img = el("img"); img.src = f.thumb || f.hd; img.loading = "lazy"; img.alt = f.nome_comum || f.nome_cientifico || "Ave"; wrap.appendChild(img);
      var badges = el("div", "badges-card");
      badges.appendChild(el("span", "selo-num", fmtNumero(f.numero)));
      var rot = rotuloEspecial(f);
      if (rot) badges.appendChild(el("span", "selo-especial", rot));
      wrap.appendChild(badges);
      var leg = el("div", "legenda");
      leg.appendChild(el("p", "comum", f.nome_comum || f.nome_cientifico || "Espécie"));
      if (f.nome_cientifico) leg.appendChild(el("p", "cientifico", f.nome_cientifico));
      var loc = fmtLocal(f.local);
      if (loc) leg.appendChild(el("p", "meta", loc));
      card.appendChild(wrap); card.appendChild(leg);
      grade.appendChild(card);
    });
    if (filtroAtivo === "todas" && !termoBusca.trim()) {
      var slot = criarVazia(proximoNumero(), estiloAtual === "galeria" ? "Faltante neste capítulo" : "Próxima figurinha da coleção");
      slot.className = "cartao-vazio";
      grade.appendChild(slot);
    }
  }

  function abrirModal(idx) {
    if (!figurinhas.length) return;
    if (modal.hidden) ultimoFoco = document.activeElement;
    indiceAtual = (idx + figurinhas.length) % figurinhas.length;
    var f = figurinhas[indiceAtual];
    modalImg.src = f.hd || f.thumb;
    modalImg.alt = f.nome_comum || f.nome_cientifico || "Ave";
    modalNumero.textContent = "Figurinha " + fmtNumero(f.numero);
    if (f.especial && f.motivo_especial) { modalSelo.textContent = f.motivo_especial; modalSelo.hidden = false; }
    else modalSelo.hidden = true;
    modalNome.textContent = f.nome_comum || f.nome_cientifico || "Espécie";
    modalCientifico.textContent = f.nome_cientifico || "";
    var det = [];
    if (f.familia) det.push("Família: " + f.familia);
    var loc = fmtLocal(f.local);
    if (loc) det.push(loc);
    if (f.data_foto) det.push("Data: " + fmtData(f.data_foto));
    modalDetalhes.textContent = det.join(" · ");
    if (f.nota) { modalNota.textContent = f.nota; modalNota.hidden = false; }
    else modalNota.hidden = true;
    modal.hidden = false;
  }

  function fecharModal() {
    modal.hidden = true;
    if (ultimoFoco && ultimoFoco.focus) ultimoFoco.focus();
  }

  function atualizarSlide() {
    var lista = slidesAtivos();
    if (!lista.length) return;
    indiceApres = (indiceApres + lista.length) % lista.length;
    var s = lista[indiceApres];
    apresImg.src = s.src; apresImg.alt = s.nome;
    apresNum.textContent = s.num; apresNome.textContent = s.nome; apresSci.textContent = s.sci; apresLocal.textContent = s.local;
    apresContador.textContent = (indiceApres + 1) + " / " + lista.length;
  }

  function pararTimerSlide() { if (timerSlide) { clearInterval(timerSlide); timerSlide = null; } apresPausa.textContent = "Reproduzir"; }
  function iniciarTimerSlide() { pararTimerSlide(); timerSlide = setInterval(function () { indiceApres += 1; atualizarSlide(); }, 6000); apresPausa.textContent = "Pausar"; }

  function abrirApresentacao(idx) {
    ultimoFoco = document.activeElement;
    fecharMenuCapa(false);
    modal.hidden = true;
    indiceApres = idx || 0;
    atualizarSlide();
    apres.hidden = false;
    iniciarTimerSlide();
    if (apresPausa.focus) apresPausa.focus();
  }

  function fecharApresentacao() { pararTimerSlide(); apres.hidden = true; if (ultimoFoco && ultimoFoco.focus) ultimoFoco.focus(); }

  btnVoltarCapa.addEventListener("click", function () { definirVisao("capa"); });
  document.getElementById("btn-fechar").addEventListener("click", fecharModal);
  document.querySelector(".modal-fundo").addEventListener("click", fecharModal);
  document.getElementById("btn-ant").addEventListener("click", function () { abrirModal(indiceAtual - 1); });
  document.getElementById("btn-prox").addEventListener("click", function () { abrirModal(indiceAtual + 1); });
  btnSlideshow.addEventListener("click", function () { abrirApresentacao(0); });
  campoBusca.addEventListener("input", function () { termoBusca = campoBusca.value || ""; renderGrade(); });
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
      else if (ev.key === "ArrowLeft") abrirModal(indiceAtual - 1);
      else if (ev.key === "ArrowRight") abrirModal(indiceAtual + 1);
    }
  });

  initTema();
  estiloAtual = resolverCapaInicial(document.documentElement.getAttribute("data-capa") || "mosaico");
  if (window.location.hash === "#album" && estiloAtual !== "galeria") visaoAtual = "album";
  document.documentElement.setAttribute("data-visao", visaoAtual);
  renderCapa();
  renderFiltros();
  renderGrade();

  var versao = document.documentElement.getAttribute("data-versao") || "";
  fetch("dados/album.json" + (versao ? ("?v=" + encodeURIComponent(versao)) : ""), { cache: "no-store" })
    .then(function (r) { return r.json(); })
    .then(function (dados) {
      dadosAlbum = dados || dadosAlbum;
      dadosAlbum.titulo = dados.titulo || capaEl.getAttribute("data-titulo") || "Meu álbum de aves";
      dadosAlbum.autor = dados.autor !== undefined ? dados.autor : (capaEl.getAttribute("data-autor") || "");
      figurinhas = Array.isArray(dados.figurinhas) ? dados.figurinhas : [];
      estiloAtual = resolverCapaInicial((dados.capa && dados.capa.estilo) ? dados.capa.estilo : "mosaico");
      renderCapa();
      renderFiltros();
      renderGrade();
    })
    .catch(function () {
      if (estiloAtual !== "galeria") vazio.hidden = false;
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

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

Reúne os 5 estilos de capa refinados após avaliação de especialistas e usuários:
  - ``mosaico`` (alias ``m2``): Mosaico de figurinhas (padrão)
  - ``caderno`` (alias ``m1``): Caderno de campo
  - ``vitrine`` (alias ``m3``): Vitrine fotográfica
  - ``colecionador`` (alias ``m4``): Capa de colecionador
  - ``galeria`` (alias ``m5``): Galeria limpa

Inclui seletor ao vivo de capa, alternância real de tema claro/escuro em todas as capas,
suporte à foto de capa de autoria do usuário, catálogo interno filtrável, modal HD e
modo apresentação em tela cheia para Smart TV (área segura contra overscan de 5%).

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
) -> str:
    """Gera o index.html completo do álbum estático iBirder Stamps."""
    titulo_limpo = titulo or "Meu álbum de aves"
    titulo_esc = html.escape(titulo_limpo)
    autor_esc = html.escape(autor) if autor else ""
    meta_robots = '\n  <meta name="robots" content="noindex, nofollow">' if noindex else ""
    subtitulo = f"Coleção de {autor_esc}" if autor_esc else "Álbum online de figurinhas de aves"
    icone = "assets/marca/ibirder_simbolo.svg" if usar_icone_svg else _FAVICON_INLINE
    estilo_esc = html.escape(capa_estilo or "mosaico")
    return f"""<!doctype html>
<html lang="pt-BR" data-capa="{estilo_esc}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{titulo_esc} — iBirder Stamps</title>{meta_robots}
  <meta name="description" content="{titulo_esc} — álbum online de figurinhas de aves criado com o iBirder Stamps.">
  <meta name="theme-color" content="#0F766E">
  <link rel="icon" type="image/svg+xml" href="{icone}">
  <link rel="manifest" href="manifest.webmanifest">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <div id="capa" class="capa-raiz" data-titulo="{titulo_esc}" data-autor="{autor_esc}" data-subtitulo="{subtitulo}" aria-label="Capa do álbum">
    <section class="capa-carregando">
      <div class="marca-wrap">
        <img class="marca-logo logo-claro" src="assets/marca/ibirder_lockup_horizontal_sem_slogan_claro.svg" alt="iBirder">
        <img class="marca-logo logo-escuro" src="assets/marca/ibirder_lockup_horizontal_sem_slogan_escuro.svg" alt="iBirder">
        <span class="marca-divisor" aria-hidden="true"></span>
        <span class="marca-modulo">Stamps</span>
      </div>
      <h1>{titulo_esc}</h1>
      <p class="sub-carregando">{subtitulo}</p>
    </section>
  </div>

  <main id="catalogo" class="catalogo" aria-label="Figurinhas do álbum">
    <div class="catalogo-topo">
      <div class="catalogo-titulo-wrap">
        <h2 class="catalogo-titulo">Álbum de figurinhas</h2>
        <span id="contador" class="contador" aria-live="polite">0 figurinhas</span>
      </div>
      <div class="catalogo-acoes">
        <a id="link-voltar-capa" href="#capa" class="btn btn-fantasma btn-voltar-capa">Topo da capa</a>
        <button id="btn-slideshow" type="button" class="btn btn-secundario btn-compacto" hidden>Apresentação</button>
      </div>
    </div>

    <div class="barra-filtros">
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

  <footer class="rodape">
    <span>{titulo_esc} · Privacidade ativa (sem GPS)</span>
    <span>Feito com iBirder Stamps</span>
  </footer>
  <script src="app.js" defer></script>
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
  --bg-studio: #EAEEEC;
  --surface: #FFFFFF;
  --surface-alt: #EDF1EF;
  --border: #CFD8D4;
  --border-subtle: #E1E7E4;
  --text: #111827;
  --text-sec: #4B5563;
  --text-muted: #5C676F;
  --teal: #0F766E;
  --teal-hover: #0B5E58;
  --teal-soft: #E0F2EF;
  --on-teal: #FFFFFF;
  --focus: #0F766E;
  --focus-on-primary: #111827;
  --special-bg: #FEF3C7;
  --special-text: #854D0E;
  --cover-pill-bg: #E0F2EF;
  --cover-pill-text: #0B5E58;
  --shadow-soft: 0 22px 52px -26px rgba(17, 24, 39, 0.16), 0 4px 14px -6px rgba(17, 24, 39, 0.08);
  --shadow-card: 0 14px 30px -18px rgba(17, 24, 39, 0.18), 0 2px 8px -2px rgba(17, 24, 39, 0.07);
  --radius-sm: 10px;
  --radius-md: 16px;
  --radius-lg: 22px;
  --font: "Figtree", "Segoe UI", system-ui, -apple-system, sans-serif;
}

@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"]) {
    --bg: #0E1514;
    --bg-studio: #090F0E;
    --surface: #16211F;
    --surface-alt: #1C2A28;
    --border: #334945;
    --border-subtle: #233330;
    --text: #E6EFED;
    --text-sec: #A1B4B0;
    --text-muted: #8FA4A0;
    --teal: #3BB8A8;
    --teal-hover: #53C8B9;
    --teal-soft: #1B3330;
    --on-teal: #071412;
    --focus: #6EE7D8;
    --focus-on-primary: #FFFFFF;
    --special-bg: #3A2B0A;
    --special-text: #FCD34D;
    --cover-pill-bg: #1B3A36;
    --cover-pill-text: #7BE6D7;
    --shadow-soft: 0 24px 60px -20px rgba(0, 0, 0, 0.56), 0 6px 18px -6px rgba(0, 0, 0, 0.42);
    --shadow-card: 0 18px 38px -14px rgba(0, 0, 0, 0.55), 0 4px 12px -4px rgba(0, 0, 0, 0.35);
  }
}

:root[data-tema="escuro"] {
  --bg: #0E1514;
  --bg-studio: #090F0E;
  --surface: #16211F;
  --surface-alt: #1C2A28;
  --border: #334945;
  --border-subtle: #233330;
  --text: #E6EFED;
  --text-sec: #A1B4B0;
  --text-muted: #8FA4A0;
  --teal: #3BB8A8;
  --teal-hover: #53C8B9;
  --teal-soft: #1B3330;
  --on-teal: #071412;
  --focus: #6EE7D8;
  --focus-on-primary: #FFFFFF;
  --special-bg: #3A2B0A;
  --special-text: #FCD34D;
  --cover-pill-bg: #1B3A36;
  --cover-pill-text: #7BE6D7;
  --shadow-soft: 0 24px 60px -20px rgba(0, 0, 0, 0.56), 0 6px 18px -6px rgba(0, 0, 0, 0.42);
  --shadow-card: 0 18px 38px -14px rgba(0, 0, 0, 0.55), 0 4px 12px -4px rgba(0, 0, 0, 0.35);
}

*, *::before, *::after {
  box-sizing: border-box;
}

html {
  scroll-behavior: smooth;
}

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

img {
  display: block;
  max-width: 100%;
}

button, a, input {
  font-family: inherit;
  color: inherit;
}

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

.cientifico {
  font-style: italic;
}

/* Troca de logo conforme o modo (claro/escuro); :root vence .marca-logo/.logo-vert */
:root .logo-escuro { display: none; }
:root .logo-claro { display: block; }

@media (prefers-color-scheme: dark) {
  :root:not([data-tema="claro"]) .logo-claro { display: none; }
  :root:not([data-tema="claro"]) .logo-escuro { display: block; }
}

:root[data-tema="escuro"] .logo-claro { display: none; }
:root[data-tema="escuro"] .logo-escuro { display: block; }

/* Marca oficial iBirder + divisor com respiro >= altura do "i" */
.marca-wrap {
  display: inline-flex;
  align-items: center;
  gap: 20px;
  padding: 4px 2px;
  text-decoration: none;
  flex-shrink: 0;
}

.marca-logo {
  width: 178px;
  height: auto;
  display: block;
  user-select: none;
}

.marca-divisor {
  width: 1px;
  height: 24px;
  background: var(--border);
  flex-shrink: 0;
}

.marca-modulo {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.01em;
  color: var(--teal);
  white-space: nowrap;
}

/* Controles de topo (Capa + Tema sempre em linha única) */
.topo-controles {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.acoes {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}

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
  transition: background-color 0.16s ease, border-color 0.16s ease, transform 0.14s ease, color 0.16s ease;
  white-space: nowrap;
}

.btn:hover {
  transform: translateY(-1px);
}

.btn-compacto {
  min-height: 38px;
  padding: 0 14px;
  font-size: 14px;
}

.btn-primario {
  background: var(--teal);
  color: var(--on-teal);
}

.btn-primario:hover {
  background: var(--teal-hover);
}

.btn-secundario {
  background: var(--surface);
  color: var(--text);
  border-color: var(--border);
}

.btn-secundario:hover {
  background: var(--surface-alt);
  border-color: var(--text-sec);
}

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

.btn-fantasma:hover {
  color: var(--text);
  border-color: var(--text-sec);
  background: var(--surface);
}

.btn-icone {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.btn-icone svg {
  width: 16px;
  height: 16px;
  display: block;
}

/* Badges e barras */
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
  background: var(--cover-pill-bg);
  color: var(--cover-pill-text);
}

.progresso-linha {
  width: 100%;
  height: 8px;
  border-radius: 999px;
  background: var(--surface-alt);
  overflow: hidden;
  border: 1px solid var(--border-subtle);
}

.progresso-barra {
  height: 100%;
  border-radius: 999px;
  background: var(--teal);
  transition: width 0.25s ease;
}

.capa-carregando {
  max-width: 1440px;
  margin: 0 auto;
  padding: 32px clamp(18px, 4vw, 64px);
}

.capa-carregando h1 {
  margin: 28px 0 8px;
  font-size: clamp(36px, 4.4vw, 60px);
}

.sub-carregando {
  margin: 0;
  color: var(--text-sec);
}

/* ==================================================================
   CAPA 1 — MOSAICO DE FIGURINHAS (padrão, m2 refinada + rigor m1)
   ================================================================== */
.capa-mosaico {
  max-width: 1440px;
  margin: 0 auto;
  padding: clamp(18px, 2.4vw, 32px) clamp(18px, 4vw, 64px) clamp(24px, 3vw, 40px);
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: clamp(18px, 2.4vw, 28px);
}

.capa-mosaico .topo {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.mosaico-hero {
  display: grid;
  grid-template-columns: minmax(0, 44fr) minmax(0, 56fr);
  align-items: center;
  gap: clamp(24px, 4.5vw, 72px);
}

.mosaico-texto {
  max-width: 490px;
}

.sobtitulo {
  margin: 0 0 10px;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--teal);
}

.capa-mosaico h1,
.capa-caderno h1 {
  margin: 0;
  font-size: clamp(36px, 4.6vw, 64px);
  line-height: 1.04;
  letter-spacing: -0.025em;
  font-weight: 700;
}

.autor {
  margin: 12px 0 0;
  font-size: clamp(16px, 1.5vw, 20px);
  color: var(--text-sec);
  font-weight: 500;
}

.progresso-bloco {
  margin: 24px 0 26px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 420px;
}

.progresso-topo {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  font-size: 14px;
  color: var(--text-sec);
}

.progresso-topo strong {
  color: var(--text);
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.progresso-pct {
  font-weight: 700;
  color: var(--teal);
  font-variant-numeric: tabular-nums;
}

.progresso-extra {
  font-size: 13px;
  color: var(--text-muted);
}

.mosaico-grade {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: clamp(12px, 1.4vw, 18px);
  max-width: 640px;
  width: 100%;
  justify-self: end;
}

.mosaico-grade.um-mais-vazio {
  grid-template-columns: minmax(0, 1.35fr) minmax(0, 0.85fr);
}

.fig-capa {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 8px 8px 12px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 9px;
  text-decoration: none;
  color: inherit;
  text-align: left;
  cursor: pointer;
  transition: transform 0.18s ease, border-color 0.18s ease;
}

.fig-capa:hover {
  transform: translateY(-2px);
  border-color: var(--teal);
}

.fig-capa-estatica {
  cursor: default;
}

.fig-capa-estatica:hover {
  transform: none;
  border-color: var(--border);
}

.fig-foto {
  position: relative;
  border-radius: 10px;
  overflow: hidden;
  aspect-ratio: 4 / 3;
  background: var(--surface-alt);
}

.fig-foto img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 20%;
}

.fig-badges {
  position: absolute;
  inset: 8px 8px auto 8px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
}

.fig-info {
  padding: 0 4px;
}

.fig-nome {
  margin: 0;
  font-size: 14px;
  font-weight: 700;
  color: var(--text);
  line-height: 1.25;
}

.fig-sci {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--text-sec);
  font-style: italic;
}

.fig-vazia {
  background: transparent;
  border: 2px dashed var(--border);
  border-radius: var(--radius-md);
  padding: 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 8px;
  color: var(--text-muted);
  min-height: 170px;
}

.fig-boas-vindas {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 24px 18px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 10px;
  min-height: 200px;
}

.vazia-simbolo {
  width: 44px;
  height: 44px;
  opacity: 0.48;
}

.fig-boas-vindas .vazia-simbolo {
  opacity: 0.9;
  width: 52px;
  height: 52px;
}

.vazia-num {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-sec);
  font-variant-numeric: tabular-nums;
}

.vazia-texto {
  font-size: 12px;
  max-width: 190px;
  line-height: 1.4;
}

.capa-rodape-linha {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--text-muted);
  border-top: 1px solid var(--border-subtle);
  padding-top: 14px;
}

/* ==================================================================
   CAPA 2 — CADERNO DE CAMPO (m1 refinada)
   ================================================================== */
.capa-caderno {
  display: flex;
  min-height: 100vh;
}

.lombada {
  width: 6px;
  background: var(--teal);
  flex-shrink: 0;
}

.caderno-wrap {
  flex: 1;
  max-width: 1920px;
  margin: 0 auto;
  padding: clamp(18px, 2.6vw, 36px) clamp(18px, 4.5vw, 72px) clamp(24px, 3vw, 44px);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: clamp(18px, 2.8vw, 36px);
}

.caderno-topo {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  width: 100%;
}

.caderno-grid {
  display: grid;
  grid-template-columns: minmax(0, 44fr) minmax(0, 56fr);
  align-items: center;
  gap: clamp(24px, 4.2vw, 68px);
}

.caderno-editorial {
  max-width: 490px;
}

.caderno-desc {
  margin: 18px 0 0;
  font-size: 15px;
  line-height: 1.58;
  color: var(--text-sec);
  max-width: 430px;
}

.caderno-metricas {
  margin: 22px 0 26px;
  padding: 14px 0;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px 18px;
  font-size: 15px;
  color: var(--text-sec);
}

.caderno-metricas strong {
  color: var(--text);
  font-variant-numeric: tabular-nums;
  font-weight: 700;
}

.caderno-metricas .sep {
  color: var(--border);
}

.caderno-moldura {
  margin: 0;
  background: var(--surface);
  padding: 14px 14px 16px;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-soft);
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.caderno-foto-wrap {
  border-radius: 14px;
  overflow: hidden;
  aspect-ratio: 4 / 3;
  background: var(--surface-alt);
}

.caderno-foto-wrap img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 22%;
}

.caderno-foto-vazia {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 28px;
  color: var(--text-muted);
  text-align: center;
}

.caderno-legenda {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px 14px;
  padding: 0 4px;
  flex-wrap: wrap;
}

.caderno-legenda-texto {
  font-size: 13px;
  color: var(--text-sec);
}

.caderno-legenda-texto strong {
  color: var(--text);
  font-weight: 600;
}

/* ==================================================================
   CAPA 3 — VITRINE FOTOGRÁFICA (m3 refinada, dual claro/escuro + TV)
   ================================================================== */
.capa-vitrine {
  position: relative;
  min-height: 100vh;
  width: 100%;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background: #0B1413;
  color: #F4F7F6;
}

.capa-vitrine.sem-foto {
  background: radial-gradient(circle at 75% 28%, #1C3E3A 0%, #0D1917 65%, #070E0D 100%);
}

:root[data-tema="claro"] .capa-vitrine.sem-foto {
  background: radial-gradient(circle at 75% 28%, #D6ECE8 0%, #ECF4F2 58%, #F4F6F5 100%);
}

.vitrine-fundo {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 62% 28%;
  z-index: 0;
}

.vitrine-scrim {
  position: absolute;
  inset: 0;
  z-index: 1;
  background:
    linear-gradient(180deg, rgba(8, 14, 13, 0.62) 0%, rgba(8, 14, 13, 0.0) 28%),
    linear-gradient(90deg, rgba(8, 14, 13, 0.86) 0%, rgba(8, 14, 13, 0.56) 38%, rgba(8, 14, 13, 0.08) 68%, rgba(8, 14, 13, 0.0) 100%),
    linear-gradient(0deg, rgba(8, 14, 13, 0.88) 0%, rgba(8, 14, 13, 0.34) 42%, rgba(8, 14, 13, 0.0) 72%);
}

:root[data-tema="claro"] .capa-vitrine .vitrine-scrim {
  background:
    linear-gradient(0deg, rgba(244, 246, 245, 0.56) 0%, rgba(244, 246, 245, 0.06) 44%, rgba(244, 246, 245, 0.0) 100%);
}

@media (prefers-color-scheme: light) {
  :root:not([data-tema="escuro"]) .capa-vitrine .vitrine-scrim {
    background:
      linear-gradient(0deg, rgba(244, 246, 245, 0.56) 0%, rgba(244, 246, 245, 0.06) 44%, rgba(244, 246, 245, 0.0) 100%);
  }
}

.vitrine-camada {
  position: relative;
  z-index: 2;
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 24px;
}

.vitrine-topo {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: clamp(18px, 2.8vw, 34px) clamp(18px, 5vw, 92px);
}

.vitrine-topo .marca-logo {
  width: 184px;
}

.vitrine-logo-branco {
  display: block;
}
.vitrine-logo-claro {
  display: none;
}

.vitrine-topo .marca-divisor {
  background: rgba(255, 255, 255, 0.42);
}

.vitrine-topo .marca-modulo {
  color: #6EE7D8;
}

.btn-vitrine-fantasma {
  background: rgba(11, 18, 17, 0.52);
  border: 1px solid rgba(255, 255, 255, 0.36);
  color: #FFFFFF;
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}

.btn-vitrine-fantasma:hover {
  background: rgba(11, 18, 17, 0.78);
  border-color: rgba(255, 255, 255, 0.7);
  color: #FFFFFF;
}

.vitrine-rodape {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
  padding: 0 clamp(18px, 5vw, 92px) clamp(26px, 4vw, 56px);
}

.vitrine-bloco {
  max-width: 600px;
}

.vitrine-sub-topo {
  margin: 0 0 10px;
  font-size: 14px;
  font-weight: 600;
  color: #6EE7D8;
  letter-spacing: 0.02em;
}

.capa-vitrine h1 {
  margin: 0;
  font-size: clamp(40px, 5.2vw, 76px);
  line-height: 1.02;
  letter-spacing: -0.028em;
  font-weight: 700;
  color: #FFFFFF;
}

.vitrine-autor {
  margin: 12px 0 0;
  font-size: clamp(17px, 1.6vw, 22px);
  color: rgba(244, 247, 246, 0.92);
  font-weight: 500;
}

.vitrine-resumo {
  margin: 16px 0 24px;
  font-size: 15px;
  color: rgba(244, 247, 246, 0.88);
  line-height: 1.5;
}

.vitrine-resumo strong {
  color: #FFFFFF;
  font-variant-numeric: tabular-nums;
}

.btn-foto-primario {
  background: #3BB8A8;
  color: #071412;
  border-color: transparent;
}

.btn-foto-primario:hover {
  background: #5AD0C1;
}

.btn-foto-sec {
  background: rgba(11, 18, 17, 0.56);
  color: #FFFFFF;
  border: 1px solid rgba(255, 255, 255, 0.45);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}

.btn-foto-sec:hover {
  background: rgba(11, 18, 17, 0.8);
  border-color: #FFFFFF;
}

.vitrine-credito {
  text-align: right;
  font-size: 13px;
  line-height: 1.45;
  color: rgba(244, 247, 246, 0.92);
  background: rgba(8, 14, 13, 0.62);
  border: 1px solid rgba(255, 255, 255, 0.22);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border-radius: 14px;
  padding: 12px 16px;
}

.vitrine-credito strong {
  display: block;
  color: #FFFFFF;
  font-weight: 600;
}

/* Transformação real de Vitrine no modo CLARO */
:root[data-tema="claro"] .capa-vitrine {
  color: #111827;
}
:root[data-tema="claro"] .vitrine-topo {
  background: rgba(244, 246, 245, 0.90);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid rgba(17, 24, 39, 0.08);
}
:root[data-tema="claro"] .vitrine-logo-branco { display: none; }
:root[data-tema="claro"] .vitrine-logo-claro { display: block; }
:root[data-tema="claro"] .vitrine-topo .marca-divisor { background: rgba(17, 24, 39, 0.2); }
:root[data-tema="claro"] .vitrine-topo .marca-modulo { color: #0F766E; }
:root[data-tema="claro"] .btn-vitrine-fantasma {
  background: rgba(255, 255, 255, 0.85);
  border-color: rgba(17, 24, 39, 0.18);
  color: #111827;
}
:root[data-tema="claro"] .btn-vitrine-fantasma:hover {
  background: #FFFFFF;
  border-color: #0F766E;
  color: #0F766E;
}
:root[data-tema="claro"] .vitrine-bloco {
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid rgba(255, 255, 255, 0.88);
  border-radius: 20px;
  padding: clamp(20px, 2.6vw, 30px) clamp(20px, 3vw, 36px);
  box-shadow: 0 20px 50px -24px rgba(17, 24, 39, 0.24);
}
:root[data-tema="claro"] .vitrine-sub-topo { color: #0F766E; }
:root[data-tema="claro"] .capa-vitrine h1 { color: #111827; }
:root[data-tema="claro"] .vitrine-autor { color: #374151; }
:root[data-tema="claro"] .vitrine-resumo { color: #4B5563; }
:root[data-tema="claro"] .vitrine-resumo strong { color: #111827; }
:root[data-tema="claro"] .btn-foto-primario {
  background: #0F766E;
  color: #FFFFFF;
}
:root[data-tema="claro"] .btn-foto-primario:hover { background: #0B5E58; }
:root[data-tema="claro"] .btn-foto-sec {
  background: rgba(255, 255, 255, 0.92);
  color: #111827;
  border-color: #CBD5D2;
}
:root[data-tema="claro"] .btn-foto-sec:hover {
  background: #EDF1EF;
  border-color: #4B5563;
}
:root[data-tema="claro"] .vitrine-credito {
  background: rgba(255, 255, 255, 0.92);
  border-color: rgba(255, 255, 255, 0.85);
  color: #374151;
  box-shadow: 0 12px 28px -14px rgba(17, 24, 39, 0.22);
}
:root[data-tema="claro"] .vitrine-credito strong { color: #111827; }

@media (prefers-color-scheme: light) {
  :root:not([data-tema="escuro"]) .capa-vitrine { color: #111827; }
  :root:not([data-tema="escuro"]) .vitrine-topo {
    background: rgba(244, 246, 245, 0.90);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(17, 24, 39, 0.08);
  }
  :root:not([data-tema="escuro"]) .vitrine-logo-branco { display: none; }
  :root:not([data-tema="escuro"]) .vitrine-logo-claro { display: block; }
  :root:not([data-tema="escuro"]) .vitrine-topo .marca-divisor { background: rgba(17, 24, 39, 0.2); }
  :root:not([data-tema="escuro"]) .vitrine-topo .marca-modulo { color: #0F766E; }
  :root:not([data-tema="escuro"]) .btn-vitrine-fantasma {
    background: rgba(255, 255, 255, 0.85);
    border-color: rgba(17, 24, 39, 0.18);
    color: #111827;
  }
  :root:not([data-tema="escuro"]) .vitrine-bloco {
    background: rgba(255, 255, 255, 0.92);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(255, 255, 255, 0.88);
    border-radius: 20px;
    padding: clamp(20px, 2.6vw, 30px) clamp(20px, 3vw, 36px);
    box-shadow: 0 20px 50px -24px rgba(17, 24, 39, 0.24);
  }
  :root:not([data-tema="escuro"]) .vitrine-sub-topo { color: #0F766E; }
  :root:not([data-tema="escuro"]) .capa-vitrine h1 { color: #111827; }
  :root:not([data-tema="escuro"]) .vitrine-autor { color: #374151; }
  :root:not([data-tema="escuro"]) .vitrine-resumo { color: #4B5563; }
  :root:not([data-tema="escuro"]) .vitrine-resumo strong { color: #111827; }
  :root:not([data-tema="escuro"]) .btn-foto-primario { background: #0F766E; color: #FFFFFF; }
  :root:not([data-tema="escuro"]) .btn-foto-sec {
    background: rgba(255, 255, 255, 0.92);
    color: #111827;
    border-color: #CBD5D2;
  }
  :root:not([data-tema="escuro"]) .vitrine-credito {
    background: rgba(255, 255, 255, 0.92);
    border-color: rgba(255, 255, 255, 0.85);
    color: #374151;
    box-shadow: 0 12px 28px -14px rgba(17, 24, 39, 0.22);
  }
  :root:not([data-tema="escuro"]) .vitrine-credito strong { color: #111827; }
}

/* ==================================================================
   CAPA 4 — CAPA DE COLECIONADOR (m4 refinada, nomes em PT + inset)
   ================================================================== */
.capa-colecionador {
  min-height: 100vh;
  background: radial-gradient(circle at 50% 18%, var(--bg) 0%, var(--bg-studio) 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: clamp(16px, 2.2vw, 34px) clamp(16px, 4vw, 56px);
  gap: 14px;
}

.colec-topo {
  width: 100%;
  max-width: 980px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
}

.livro {
  width: 100%;
  max-width: 980px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: inset 0 5px 0 0 var(--teal), var(--shadow-soft);
  padding: clamp(26px, 3vw, 42px) clamp(20px, 4.2vw, 54px);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: clamp(16px, 2vw, 24px);
}

.logo-vert-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 4px 10px;
}

.logo-vert {
  width: 132px;
  height: auto;
  display: block;
}

.logo-stamps {
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--teal);
}

.triptico {
  width: 100%;
  max-width: 820px;
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.triptico[data-qtd="1"] {
  max-width: 560px;
  grid-template-columns: 1fr;
}

.triptico[data-qtd="2"] {
  max-width: 680px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.painel-ave {
  background: var(--surface-alt);
  border: 1px solid var(--border-subtle);
  border-radius: 12px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.painel-ave-img {
  aspect-ratio: 4 / 3;
  overflow: hidden;
  background: var(--surface-alt);
}

.painel-ave-img img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 22%;
}

.painel-ave-leg {
  padding: 8px 10px 10px;
  background: var(--surface);
  border-top: 1px solid var(--border-subtle);
  text-align: center;
}

.painel-ave-comum {
  display: block;
  font-size: 13px;
  font-weight: 700;
  color: var(--text);
  line-height: 1.25;
}

.painel-ave-sci {
  display: block;
  margin-top: 2px;
  font-size: 12px;
  font-style: italic;
  color: var(--text-sec);
}

.capa-colecionador h1 {
  margin: 0;
  font-size: clamp(32px, 4.2vw, 56px);
  line-height: 1.06;
  letter-spacing: -0.025em;
  font-weight: 700;
}

.colec-sub {
  margin: 8px 0 0;
  font-size: clamp(15px, 1.4vw, 19px);
  color: var(--text-sec);
}

.linha-edicao {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px 18px;
  font-size: 13px;
  color: var(--text-muted);
  padding-top: 14px;
  border-top: 1px solid var(--border-subtle);
  width: 100%;
  max-width: 600px;
}

.linha-edicao strong {
  color: var(--text);
  font-variant-numeric: tabular-nums;
}

/* ==================================================================
   CAPA 5 — GALERIA LIMPA (m5 refinada, integrada ao catálogo)
   ================================================================== */
.capa-galeria {
  max-width: 1520px;
  margin: 0 auto;
  padding: clamp(16px, 2.2vw, 28px) clamp(16px, 4vw, 64px) 0;
  width: 100%;
}

.faixa-capa {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-soft);
  padding: clamp(18px, 2.4vw, 28px) clamp(18px, 3vw, 36px);
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.faixa-capa .topo {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.galeria-miolo {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}

.galeria-texto {
  flex: 1 1 320px;
}

.capa-galeria h1 {
  margin: 0;
  font-size: clamp(30px, 3.6vw, 48px);
  line-height: 1.06;
  letter-spacing: -0.025em;
  font-weight: 700;
}

.galeria-progresso {
  margin-top: 12px;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--text-sec);
}

.galeria-progresso strong {
  color: var(--text);
  font-variant-numeric: tabular-nums;
}

.progresso-mini {
  width: 150px;
}

.galeria-acoes-wrap {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
}

.galeria-miniatura-capa {
  margin: 0;
  width: 168px;
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 6px 6px 8px;
  flex-shrink: 0;
}

.galeria-miniatura-capa img {
  width: 100%;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  object-position: center 22%;
  border-radius: 8px;
}

.galeria-miniatura-capa figcaption {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-sec);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  text-align: center;
}

/* ==================================================================
   CATÁLOGO INTERNO (usado por todas as 5 capas)
   ================================================================== */
.catalogo {
  flex: 1;
  width: 100%;
  max-width: 1520px;
  margin: 0 auto;
  padding: clamp(24px, 3vw, 40px) clamp(16px, 4vw, 64px) 48px;
}

:root[data-capa="galeria"] .catalogo {
  padding-top: 22px;
}

.catalogo-topo {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.catalogo-titulo-wrap {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.catalogo-titulo {
  margin: 0;
  font-size: clamp(20px, 2vw, 26px);
  font-weight: 700;
  letter-spacing: -0.015em;
}

:root[data-capa="galeria"] .catalogo-topo .catalogo-titulo-wrap .catalogo-titulo {
  font-size: 18px;
  color: var(--text-sec);
  font-weight: 600;
}

:root[data-capa="galeria"] .btn-voltar-capa,
:root[data-capa="galeria"] #btn-slideshow {
  display: none;
}

.contador {
  font-size: 13px;
  font-weight: 600;
  background: var(--teal-soft);
  color: var(--teal);
  padding: 5px 12px;
  border-radius: 999px;
}

.catalogo-acoes {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.barra-filtros {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 20px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border-subtle);
}

.capitulos {
  display: flex;
  align-items: center;
  gap: 8px;
  overflow-x: auto;
  scrollbar-width: none;
  max-width: 100%;
  padding-bottom: 2px;
}

.capitulos::-webkit-scrollbar {
  display: none;
}

.aba {
  border: 1px solid var(--border);
  background: var(--surface);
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

.aba:hover {
  color: var(--text);
  border-color: var(--text-sec);
}

.aba.ativa {
  background: var(--teal-soft);
  border-color: var(--teal);
  color: var(--teal);
}

.busca-wrap {
  flex: 0 1 260px;
  min-width: 190px;
}

.busca-wrap input {
  width: 100%;
  min-height: 38px;
  padding: 0 14px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface);
  font-size: 14px;
  color: var(--text);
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

.vazio[hidden] {
  display: none;
}

.vazio h2 {
  margin: 8px 0 4px;
  color: var(--teal);
}

.vazio p {
  margin: 0;
  color: var(--text-sec);
  line-height: 1.55;
}

.sem-resultados {
  text-align: center;
  color: var(--text-sec);
  padding: 32px 16px;
}

.grade {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}

.figurinha {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  overflow: hidden;
  padding: 8px 8px 12px;
  text-align: left;
  cursor: pointer;
  color: inherit;
  display: flex;
  flex-direction: column;
  gap: 10px;
  box-shadow: var(--shadow-card);
  transition: transform 0.16s ease, border-color 0.16s ease;
}

.figurinha:hover {
  transform: translateY(-2px);
  border-color: var(--teal);
}

.foto-wrap {
  aspect-ratio: 4 / 3;
  border-radius: 10px;
  background: var(--surface-alt);
  position: relative;
  overflow: hidden;
}

.foto-wrap img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 22%;
  display: block;
}

.badges-card {
  position: absolute;
  inset: 8px 8px auto 8px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
}

.legenda {
  padding: 0 4px;
}

.legenda .comum {
  font-weight: 700;
  font-size: 15px;
  line-height: 1.25;
  margin: 0 0 2px;
}

.legenda .cientifico {
  font-style: italic;
  font-size: 13px;
  color: var(--text-sec);
  margin: 0;
}

.legenda .meta {
  font-size: 12px;
  color: var(--text-muted);
  margin: 6px 0 0;
}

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

.menu-capa[hidden] {
  display: none;
}

.menu-capa-titulo {
  padding: 8px 12px 6px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.03em;
  text-transform: uppercase;
  color: var(--text-muted);
}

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

.menu-capa-item:hover {
  background: var(--surface-alt);
}

.menu-capa-item[aria-checked="true"] {
  background: var(--teal-soft);
  border-color: var(--teal);
}

.menu-capa-item strong {
  display: block;
  font-size: 14px;
  font-weight: 600;
}

.menu-capa-item small {
  display: block;
  font-size: 12px;
  color: var(--text-sec);
  margin-top: 2px;
  line-height: 1.3;
}

.menu-capa-check {
  color: var(--teal);
  font-weight: 700;
  font-size: 15px;
  flex-shrink: 0;
  margin-top: 1px;
}

.menu-capa-sep {
  height: 1px;
  background: var(--border-subtle);
  margin: 4px 8px;
}

.menu-capa-reset {
  width: 100%;
  background: transparent;
  border: none;
  border-radius: 10px;
  padding: 9px 12px;
  font-size: 13px;
  font-weight: 600;
  color: var(--teal);
  text-align: left;
  cursor: pointer;
}

.menu-capa-reset:hover {
  background: var(--surface-alt);
}

/* ==================================================================
   MODAL HD DA FIGURINHA
   ================================================================== */
.modal {
  position: fixed;
  inset: 0;
  z-index: 70;
  display: grid;
  place-items: center;
  padding: max(16px, 3vw);
}

.modal[hidden] {
  display: none;
}

.modal-fundo {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.78);
}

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

.modal-imagem-wrap {
  background: #0A1110;
  display: grid;
  place-items: center;
  min-height: 280px;
}

.modal-imagem-wrap img {
  max-width: 100%;
  max-height: 82vh;
  object-fit: contain;
  display: block;
}

.modal-info {
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.modal-info h2 {
  margin: 0;
  font-size: 22px;
  line-height: 1.2;
}

.modal-info .cientifico {
  color: var(--text-sec);
  margin: 0;
}

.detalhes, .nota {
  margin: 0;
  font-size: 14px;
  line-height: 1.5;
  color: var(--text-sec);
}

.numero {
  font-size: 13px;
  font-weight: 700;
  color: var(--teal);
  font-variant-numeric: tabular-nums;
}

.badge-especial {
  align-self: flex-start;
  background: var(--special-bg);
  color: var(--special-text);
  font-size: 12px;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 999px;
}

.modal-nav {
  margin-top: auto;
  display: flex;
  gap: 8px;
  padding-top: 14px;
}

.btn-fechar {
  position: absolute;
  top: 12px;
  right: 12px;
  z-index: 2;
  width: 36px;
  height: 36px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  cursor: pointer;
  display: grid;
  place-items: center;
  font-size: 15px;
}

/* ==================================================================
   MODO APRESENTAÇÃO EM TELA CHEIA (Smart TV — margem overscan 5%)
   ================================================================== */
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

.apresentacao[hidden] {
  display: none;
}

.apres-topo {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.apres-topo .marca-divisor {
  background: rgba(255, 255, 255, 0.35);
}

.apres-topo .marca-modulo {
  color: #6EE7D8;
}

.apres-controles-topo {
  display: flex;
  align-items: center;
  gap: 12px;
}

.apres-contador {
  font-size: 16px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: rgba(244, 247, 246, 0.85);
}

.apres-palco {
  flex: 1;
  min-height: 0;
  display: grid;
  place-items: center;
}

.apres-palco img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  border-radius: 12px;
}

.apres-rodape {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  flex-wrap: wrap;
}

.apres-legenda {
  display: flex;
  align-items: baseline;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 17px;
}

.apres-legenda strong {
  font-size: clamp(18px, 1.8vw, 24px);
}

.apres-local {
  color: rgba(244, 247, 246, 0.78);
  font-size: 15px;
}

.apres-nav {
  display: flex;
  align-items: center;
  gap: 10px;
}

.apres-btn {
  min-height: 44px;
  padding: 0 16px;
  font-size: 14px;
  background: rgba(255, 255, 255, 0.10);
  color: #FFFFFF;
  border: 1px solid rgba(255, 255, 255, 0.30);
}

.apres-btn:hover {
  background: rgba(255, 255, 255, 0.22);
}

.apres-btn-primario {
  min-height: 44px;
  padding: 0 20px;
  font-size: 14px;
  background: #3BB8A8;
  color: #071412;
  border: 1px solid transparent;
}

.apres-btn-primario:hover {
  background: #5AD0C1;
}

.rodape {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 16px clamp(16px, 4vw, 64px);
  font-size: 13px;
  color: var(--text-muted);
  border-top: 1px solid var(--border-subtle);
}

/* ==================================================================
   RESPONSIVIDADE — Smart TV (>= 1700px)
   ================================================================== */
@media (min-width: 1700px) {
  .marca-wrap { gap: 26px; }
  .marca-logo { width: 224px; }
  .marca-modulo { font-size: 19px; }
  .vitrine-topo .marca-logo { width: 230px; }
  .btn { min-height: 58px; padding: 0 30px; font-size: 19px; }
  .btn-compacto, .btn-fantasma { min-height: 48px; padding: 0 20px; font-size: 17px; }
  .capa-mosaico { max-width: 1920px; padding: 54px 96px 64px; }
  .capa-mosaico h1, .capa-caderno h1 { font-size: 76px; }
  .mosaico-grade { max-width: 820px; gap: 22px; }
  .progresso-linha { height: 12px; }
  .progresso-topo { font-size: 20px; }
  .progresso-extra, .capa-rodape-linha, .linha-edicao { font-size: 18px; }
  .fig-nome { font-size: 20px; }
  .fig-sci { font-size: 16px; }
  .selo-num, .selo-especial, .selo-capa { font-size: 15px; padding: 4px 12px; }
  .caderno-wrap { padding: 54px 96px 64px; }
  .caderno-desc, .caderno-metricas, .caderno-legenda-texto { font-size: 20px; }
  .vitrine-topo { padding: 52px 96px; }
  .vitrine-rodape { padding: 0 96px 88px; }
  .vitrine-sub-topo { font-size: 20px; }
  .vitrine-resumo { font-size: 20px; }
  .vitrine-credito { font-size: 18px; }
  .colec-topo, .livro { max-width: 1320px; }
  .livro { padding: 52px 72px; gap: 30px; }
  .logo-vert { width: 168px; }
  .logo-stamps { font-size: 16px; }
  .capa-colecionador h1 { font-size: 68px; }
  .painel-ave-comum { font-size: 17px; }
  .painel-ave-sci { font-size: 15px; }
  .capa-galeria { max-width: 1920px; padding: 44px 96px 0; }
  .galeria-miniatura-capa { width: 220px; }
  .catalogo { max-width: 1920px; padding: 44px 96px 72px; }
  .grade { gap: 24px; }
  .legenda .comum { font-size: 19px; }
  .legenda .cientifico, .legenda .meta { font-size: 16px; }
  .aba { font-size: 17px; padding: 10px 20px; }
  .rodape { padding: 20px 96px; font-size: 16px; }
}

/* ==================================================================
   RESPONSIVIDADE — Tablet e Mobile
   ================================================================== */
@media (max-width: 1120px) {
  .grade { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}

@media (max-width: 900px) {
  .mosaico-hero,
  .caderno-grid {
    grid-template-columns: 1fr;
    gap: 20px;
  }
  .mosaico-grade {
    max-width: 100%;
    justify-self: stretch;
  }
  .capa-mosaico {
    min-height: auto;
    padding: 16px 14px 28px;
    gap: 18px;
  }
  .caderno-wrap {
    padding: 16px 14px 24px;
    gap: 16px;
  }
  .caderno-desc {
    margin-top: 10px;
    font-size: 14px;
    line-height: 1.45;
  }
  .caderno-metricas {
    margin: 12px 0 14px;
    padding: 10px 0;
    font-size: 14px;
    gap: 6px 12px;
  }
  .caderno-moldura {
    padding: 10px 10px 12px;
    gap: 8px;
  }
  .progresso-bloco {
    margin: 16px 0 18px;
  }
  .acoes .btn {
    flex: 1 1 auto;
  }
  .vitrine-rodape {
    align-items: flex-start;
    padding: 0 16px 28px;
    gap: 16px;
  }
  .vitrine-credito {
    text-align: left;
  }
}

@media (max-width: 720px) {
  .modal-cartao { grid-template-columns: 1fr; }
  .galeria-miniatura-capa { display: none; }
  .grade { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
  .figurinha { padding: 6px 6px 10px; }
  .legenda .comum { font-size: 13px; }
  .legenda .cientifico { font-size: 12px; }
  .triptico { gap: 8px; }
  .triptico:not([data-qtd="1"]) {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .triptico[data-qtd="3"] .painel-ave:first-child {
    grid-column: 1 / -1;
  }
  .painel-ave-comum { font-size: 12px; }
  .painel-ave-sci { display: none; }
}

@media (max-width: 680px) {
  .marca-wrap { gap: 14px; }
  .marca-logo,
  .vitrine-topo .marca-logo { width: 162px; }
  .marca-divisor { height: 20px; }
  .marca-modulo { font-size: 13px; }
  .capa-galeria { padding: 14px 14px 0; }
  .faixa-capa { padding: 14px 14px 12px; gap: 14px; }
  .catalogo { padding: 20px 14px 36px; }
  .capitulos {
    -webkit-mask-image: linear-gradient(90deg, #000 0%, #000 88%, transparent 100%);
    mask-image: linear-gradient(90deg, #000 0%, #000 88%, transparent 100%);
    padding-right: 22px;
  }
  .rodape { padding: 14px; }
  .vitrine-topo { padding: 14px; }
  .livro { padding: 22px 16px 20px; gap: 16px; }
  .logo-vert { width: 124px; }
  .mosaico-grade.um-mais-vazio { grid-template-columns: 1fr; }
  .fig-vazia { min-height: 142px; padding: 12px; }
}

@media (max-width: 520px) {
  .marca-logo,
  .vitrine-topo .marca-logo { width: 160px; }
  .marca-wrap { gap: 12px; }
  .topo-controles { gap: 6px; }
  .btn-tema-texto { display: none; }
  .btn-capa-topo {
    min-height: 36px;
    padding: 0 9px;
    gap: 5px;
    font-size: 13px;
  }
  .btn-tema-topo {
    width: 36px;
    min-height: 36px;
    padding: 0;
  }
  .capa-galeria { padding: 10px 8px 0; }
  .faixa-capa { padding: 12px 9px; }
  .faixa-capa .topo { gap: 6px; }
  .faixa-capa .topo-controles { gap: 4px; }
  .faixa-capa .marca-modulo { font-size: 12px; }
  .faixa-capa .btn-capa-topo { gap: 4px; padding: 0 7px; font-size: 12px; min-height: 34px; }
  .faixa-capa .btn-tema-topo { width: 34px; min-height: 34px; }
  .caderno-wrap,
  .capa-mosaico {
    padding-left: 12px;
    padding-right: 12px;
  }
}

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  * { transition: none !important; animation: none !important; }
}
"""


JS_ALBUM = """(function () {
  var CAPAS = [
    { id: "mosaico", alias: "m2", nome: "Mosaico de figurinhas", desc: "Destaque e progresso da coleção" },
    { id: "caderno", alias: "m1", nome: "Caderno de campo", desc: "Editorial com foto emoldurada" },
    { id: "vitrine", alias: "m3", nome: "Vitrine fotográfica", desc: "Foto em tela cheia e alto impacto" },
    { id: "colecionador", alias: "m4", nome: "Capa de colecionador", desc: "Estilo livro de mesa com tríptico" },
    { id: "galeria", alias: "m5", nome: "Galeria limpa", desc: "Entrada direta na grade de fotos" }
  ];
  var ALIAS_CAPA = { m1: "caderno", m2: "mosaico", m3: "vitrine", m4: "colecionador", m5: "galeria" };
  var METAS = [10, 25, 50, 100, 250, 500, 1000, 1759];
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
  var indiceAtual = -1;
  var indiceApres = 0;
  var timerSlide = null;
  var ultimoFoco = null;
  var ultimoBtnCapa = null;

  function normCapa(v) {
    var k = String(v || "").trim().toLowerCase();
    if (ALIAS_CAPA[k]) return ALIAS_CAPA[k];
    for (var i = 0; i < CAPAS.length; i++) {
      if (CAPAS[i].id === k) return k;
    }
    return "mosaico";
  }

  function storageGet(k) {
    try { return window.localStorage.getItem(k); } catch (_e) { return null; }
  }

  function storageSet(k, v) {
    try { window.localStorage.setItem(k, v); } catch (_e) {}
  }

  function storageDel(k) {
    try { window.localStorage.removeItem(k); } catch (_e) {}
  }

  function temaAtual() {
    var attr = document.documentElement.getAttribute("data-tema");
    if (attr === "claro" || attr === "escuro") return attr;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "escuro" : "claro";
  }

  function aplicarTema(tema, persistir) {
    var t = tema === "escuro" ? "escuro" : "claro";
    document.documentElement.setAttribute("data-tema", t);
    if (persistir) storageSet("ibirder_stamps_tema", t);
    atualizarBotaoTema();
  }

  function atualizarBotaoTema() {
    var btn = document.getElementById("btn-tema");
    if (!btn) return;
    var escuro = temaAtual() === "escuro";
    var rotulo = escuro ? "Modo claro" : "Modo escuro";
    btn.setAttribute("aria-label", rotulo);
    btn.setAttribute("title", rotulo);
    btn.innerHTML = '<span class="btn-icone">' + (escuro ? ICONE_SOL : ICONE_LUA) +
      '</span><span class="btn-tema-texto">' + rotulo + "</span>";
  }

  function initTema() {
    var params = new URLSearchParams(window.location.search);
    var pTema = params.get("tema");
    if (pTema === "claro" || pTema === "escuro") {
      aplicarTema(pTema, false);
      return;
    }
    var salvo = storageGet("ibirder_stamps_tema");
    if (salvo === "claro" || salvo === "escuro") {
      aplicarTema(salvo, false);
      return;
    }
    atualizarBotaoTema();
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
    var especies = {};
    var biomas = {};
    var especiais = 0;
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
    for (var i = 0; i < METAS.length; i++) {
      if (nEsp < METAS[i]) {
        meta = METAS[i];
        break;
      }
    }
    var pct = meta > 0 ? Math.min(100, Math.round((nEsp / meta) * 100)) : 0;
    return {
      totalFigurinhas: figurinhas.length,
      totalEspecies: nEsp,
      totalBiomas: nBio,
      totalEspeciais: especiais,
      meta: meta,
      pct: pct
    };
  }

  function textoExtraMetricas(m) {
    var partes = [];
    if (m.totalFigurinhas > m.totalEspecies) {
      partes.push(m.totalFigurinhas + " fotos");
    }
    if (m.totalBiomas > 0) {
      partes.push(m.totalBiomas + (m.totalBiomas === 1 ? " bioma" : " biomas"));
    }
    if (m.totalEspeciais > 0) {
      partes.push(m.totalEspeciais + (m.totalEspeciais === 1 ? " especial" : " especiais"));
    }
    return partes.join(" · ");
  }

  function ordenarPorNumero(lista) {
    return lista.slice().sort(function (a, b) {
      return (Number(a.numero) || 0) - (Number(b.numero) || 0);
    });
  }

  function proximoNumero() {
    var max = 0;
    figurinhas.forEach(function (f) {
      var n = Number(f.numero) || 0;
      if (n > max) max = n;
    });
    return max + 1;
  }

  function resolverCapaFoto() {
    var c = dadosAlbum.capa || {};
    var origem = c.foto_origem || "automatica";
    if (origem === "personalizada" && (c.foto_hd || c.foto_thumb)) {
      return {
        origem: "personalizada",
        thumb: c.foto_thumb || c.foto_hd,
        hd: c.foto_hd || c.foto_thumb,
        legenda: c.legenda || dadosAlbum.titulo || "Foto de capa",
        sub: c.autor_foto ? ("Foto de " + c.autor_foto) : (dadosAlbum.autor ? ("Foto de " + dadosAlbum.autor) : "Foto de capa do álbum"),
        badge: "Capa",
        badgeTipo: "capa",
        figurinha: null
      };
    }
    if (origem === "figurinha" && c.figurinha_id) {
      for (var i = 0; i < figurinhas.length; i++) {
        if (figurinhas[i].id === c.figurinha_id) {
          var fg = figurinhas[i];
          return {
            origem: "figurinha",
            thumb: fg.hd || fg.thumb,
            hd: fg.hd || fg.thumb,
            numero: fg.numero,
            legenda: fg.nome_comum || fg.nome_cientifico || "Espécie",
            cientifico: fg.nome_cientifico || "",
            local: fmtLocal(fg.local),
            badge: rotuloEspecial(fg),
            badgeTipo: "especial",
            figurinha: fg
          };
        }
      }
    }
    if (figurinhas.length > 0) {
      var primeira = null;
      for (var j = 0; j < figurinhas.length; j++) {
        if (figurinhas[j].especial) { primeira = figurinhas[j]; break; }
      }
      if (!primeira) primeira = ordenarPorNumero(figurinhas)[0];
      return {
        origem: "automatica",
        thumb: primeira.hd || primeira.thumb,
        hd: primeira.hd || primeira.thumb,
        numero: primeira.numero,
        legenda: primeira.nome_comum || primeira.nome_cientifico || "Espécie",
        cientifico: primeira.nome_cientifico || "",
        local: fmtLocal(primeira.local),
        badge: rotuloEspecial(primeira),
        badgeTipo: "especial",
        figurinha: primeira
      };
    }
    return null;
  }

  function criarMarca(variante) {
    var a = el("a", "marca-wrap");
    a.href = "#capa";
    a.setAttribute("aria-label", "iBirder Stamps");
    if (variante === "branco") {
      var imgB = el("img", "marca-logo vitrine-logo-branco");
      imgB.src = "assets/marca/ibirder_lockup_horizontal_1cor_branco.svg";
      imgB.alt = "iBirder";
      var imgC = el("img", "marca-logo vitrine-logo-claro");
      imgC.src = "assets/marca/ibirder_lockup_horizontal_sem_slogan_claro.svg";
      imgC.alt = "iBirder";
      a.appendChild(imgB);
      a.appendChild(imgC);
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

  function criarControlesTopo(classeExtra) {
    var wrap = el("div", "topo-controles");
    var btnCapa = el("button", "btn btn-fantasma btn-capa-topo" + (classeExtra ? " " + classeExtra : ""));
    btnCapa.type = "button";
    btnCapa.id = "btn-capa";
    btnCapa.setAttribute("aria-haspopup", "menu");
    btnCapa.setAttribute("aria-expanded", "false");
    btnCapa.setAttribute("aria-controls", "menu-capa");
    btnCapa.setAttribute("aria-label", "Trocar estilo da capa");
    btnCapa.innerHTML = '<span class="btn-icone">' + ICONE_CAPA + "</span><span>Capa</span>";
    btnCapa.addEventListener("click", function (ev) {
      ev.stopPropagation();
      alternarMenuCapa(btnCapa);
    });

    var btnTema = el("button", "btn btn-fantasma btn-tema-topo" + (classeExtra ? " " + classeExtra : ""));
    btnTema.type = "button";
    btnTema.id = "btn-tema";
    btnTema.addEventListener("click", function () {
      aplicarTema(temaAtual() === "escuro" ? "claro" : "escuro", true);
    });

    wrap.appendChild(btnCapa);
    wrap.appendChild(btnTema);
    return wrap;
  }

  function criarAcoesHero(classePrimario, classeSecundario, esconderFolhear) {
    var acoes = el("div", "acoes");
    if (!esconderFolhear) {
      var aFolhear = el("a", "btn " + (classePrimario || "btn-primario"), "Folhear álbum");
      aFolhear.href = "#catalogo";
      acoes.appendChild(aFolhear);
    }
    if (figurinhas.length > 0) {
      var btnApres = el("button", "btn " + (classeSecundario || "btn-secundario"), "Apresentação");
      btnApres.type = "button";
      btnApres.addEventListener("click", function () { abrirApresentacao(0); });
      acoes.appendChild(btnApres);
    }
    return acoes;
  }

  function criarCartaoVazio(num, texto) {
    var div = el("div", "fig-vazia");
    div.setAttribute("aria-label", "Espaço vazio número " + num + " para próxima figurinha");
    var s1 = el("img", "vazia-simbolo logo-claro");
    s1.src = "assets/marca/ibirder_simbolo.svg";
    s1.alt = "";
    s1.setAttribute("aria-hidden", "true");
    var s2 = el("img", "vazia-simbolo logo-escuro");
    s2.src = "assets/marca/ibirder_simbolo_escuro.svg";
    s2.alt = "";
    s2.setAttribute("aria-hidden", "true");
    div.appendChild(s1);
    div.appendChild(s2);
    div.appendChild(el("span", "vazia-num", fmtNumero(num)));
    div.appendChild(el("span", "vazia-texto", texto || "Próxima figurinha da coleção"));
    return div;
  }

  function criarCartaoCapaPersonalizada(capaFoto) {
    var card = el("article", "fig-capa fig-capa-estatica");
    var fwrap = el("div", "fig-foto");
    var img = el("img");
    img.src = capaFoto.hd || capaFoto.thumb;
    img.alt = capaFoto.legenda || "Foto de capa";
    fwrap.appendChild(img);
    var badges = el("div", "fig-badges");
    badges.appendChild(el("span", "selo-capa", "Capa"));
    fwrap.appendChild(badges);
    var info = el("div", "fig-info");
    info.appendChild(el("p", "fig-nome", capaFoto.legenda || "Foto de capa"));
    if (capaFoto.sub) info.appendChild(el("p", "fig-sci", capaFoto.sub));
    card.appendChild(fwrap);
    card.appendChild(info);
    return card;
  }

  function criarCartaoFigurinhaCapa(fg) {
    var idx = figurinhas.indexOf(fg);
    var btn = el("button", "fig-capa");
    btn.type = "button";
    btn.addEventListener("click", function () { if (idx >= 0) abrirModal(idx); });
    var fwrap = el("div", "fig-foto");
    var img = el("img");
    img.src = fg.thumb || fg.hd;
    img.alt = fg.nome_comum || fg.nome_cientifico || "Ave";
    fwrap.appendChild(img);
    var badges = el("div", "fig-badges");
    badges.appendChild(el("span", "selo-num", fmtNumero(fg.numero)));
    var rot = rotuloEspecial(fg);
    if (rot) badges.appendChild(el("span", "selo-especial", rot));
    fwrap.appendChild(badges);
    var info = el("div", "fig-info");
    info.appendChild(el("p", "fig-nome", fg.nome_comum || fg.nome_cientifico || "Espécie"));
    if (fg.nome_cientifico) info.appendChild(el("p", "fig-sci", fg.nome_cientifico));
    btn.appendChild(fwrap);
    btn.appendChild(info);
    return btn;
  }

  function criarBlocoProgresso(m) {
    var bloco = el("div", "progresso-bloco");
    bloco.setAttribute("aria-label", "Progresso da coleção");
    var topo = el("div", "progresso-topo");
    var texto = el("span");
    texto.appendChild(el("strong", "", String(m.totalEspecies)));
    texto.appendChild(document.createTextNode(" de " + m.meta + " espécies"));
    topo.appendChild(texto);
    topo.appendChild(el("span", "progresso-pct", m.pct + "%"));
    var trilha = el("div", "progresso-linha");
    trilha.setAttribute("role", "progressbar");
    trilha.setAttribute("aria-valuenow", String(m.pct));
    trilha.setAttribute("aria-valuemin", "0");
    trilha.setAttribute("aria-valuemax", "100");
    var barra = el("div", "progresso-barra");
    barra.style.width = m.pct + "%";
    if (m.totalEspecies > 0) barra.style.minWidth = "4px";
    trilha.appendChild(barra);
    bloco.appendChild(topo);
    bloco.appendChild(trilha);
    var extra = textoExtraMetricas(m);
    if (extra) bloco.appendChild(el("span", "progresso-extra", extra));
    return bloco;
  }

  function renderMosaico(m, capaFoto) {
    var sec = el("section", "capa-mosaico");
    var topo = el("header", "topo");
    topo.appendChild(criarMarca());
    topo.appendChild(criarControlesTopo());
    sec.appendChild(topo);

    var hero = el("div", "mosaico-hero");
    var left = el("div", "mosaico-texto");
    left.appendChild(el("h1", "", dadosAlbum.titulo));
    left.appendChild(el("p", "autor", dadosAlbum.autor ? ("Coleção de " + dadosAlbum.autor) : "Álbum online de figurinhas de aves"));
    left.appendChild(criarBlocoProgresso(m));
    left.appendChild(criarAcoesHero("btn-primario", "btn-secundario", false));
    hero.appendChild(left);

    var gradeM = el("div", "mosaico-grade");
    var ordenadas = ordenarPorNumero(figurinhas);
    var prox = proximoNumero();

    if (capaFoto && capaFoto.origem === "personalizada") {
      gradeM.appendChild(criarCartaoCapaPersonalizada(capaFoto));
      if (ordenadas.length === 0) {
        gradeM.classList.add("um-mais-vazio");
        gradeM.appendChild(criarCartaoVazio(1, "Próxima figurinha da coleção"));
      } else {
        ordenadas.slice(0, 2).forEach(function (fg) { gradeM.appendChild(criarCartaoFigurinhaCapa(fg)); });
        gradeM.appendChild(criarCartaoVazio(prox, "Próxima figurinha da coleção"));
      }
    } else if (capaFoto && capaFoto.origem === "figurinha" && capaFoto.figurinha) {
      gradeM.appendChild(criarCartaoFigurinhaCapa(capaFoto.figurinha));
      var outras = ordenadas.filter(function (f) { return f.id !== capaFoto.figurinha.id; });
      outras.slice(0, 2).forEach(function (fg) { gradeM.appendChild(criarCartaoFigurinhaCapa(fg)); });
      gradeM.appendChild(criarCartaoVazio(prox, "Próxima figurinha da coleção"));
    } else if (ordenadas.length === 0) {
      gradeM.classList.add("um-mais-vazio");
      var bv = el("div", "fig-boas-vindas");
      var s1 = el("img", "vazia-simbolo logo-claro");
      s1.src = "assets/marca/ibirder_simbolo.svg";
      s1.alt = "";
      var s2 = el("img", "vazia-simbolo logo-escuro");
      s2.src = "assets/marca/ibirder_simbolo_escuro.svg";
      s2.alt = "";
      bv.appendChild(s1);
      bv.appendChild(s2);
      bv.appendChild(el("p", "fig-nome", "Álbum pronto para começar"));
      bv.appendChild(el("span", "vazia-texto", "Publique sua primeira foto no iBirder para preencher o mosaico."));
      gradeM.appendChild(bv);
      gradeM.appendChild(criarCartaoVazio(1, "Primeira figurinha"));
    } else {
      ordenadas.slice(0, 3).forEach(function (fg) { gradeM.appendChild(criarCartaoFigurinhaCapa(fg)); });
      gradeM.appendChild(criarCartaoVazio(prox, "Próxima figurinha da coleção"));
    }

    hero.appendChild(gradeM);
    sec.appendChild(hero);

    var rod = el("div", "capa-rodape-linha");
    rod.appendChild(el("span", "", m.totalEspecies + (m.totalEspecies === 1 ? " espécie" : " espécies") + " · " + m.totalFigurinhas + (m.totalFigurinhas === 1 ? " figurinha" : " figurinhas")));
    rod.appendChild(el("span", "", "Privacidade ativa · Sem coordenadas de GPS"));
    sec.appendChild(rod);
    return sec;
  }

  function renderCaderno(m, capaFoto) {
    var sec = el("section", "capa-caderno");
    var lombada = el("div", "lombada");
    lombada.setAttribute("aria-hidden", "true");
    sec.appendChild(lombada);

    var wrap = el("div", "caderno-wrap");
    var topo = el("header", "caderno-topo");
    topo.appendChild(criarMarca());
    topo.appendChild(criarControlesTopo());
    wrap.appendChild(topo);

    var grid = el("div", "caderno-grid");
    var ed = el("div", "caderno-editorial");
    ed.appendChild(el("p", "sobtitulo", "Álbum de figurinhas"));
    ed.appendChild(el("h1", "", dadosAlbum.titulo));
    ed.appendChild(el("p", "autor", dadosAlbum.autor ? ("Coleção de " + dadosAlbum.autor) : "Registros de campo"));
    ed.appendChild(el("p", "caderno-desc", "Registros fotográficos reunidos sem coordenadas de GPS e com proteção para espécies ameaçadas."));

    var met = el("div", "caderno-metricas");
    var sp1 = el("span");
    sp1.appendChild(el("strong", "", String(m.totalEspecies)));
    sp1.appendChild(document.createTextNode(m.totalEspecies === 1 ? " espécie" : " espécies"));
    met.appendChild(sp1);
    if (m.totalBiomas > 0) {
      met.appendChild(el("span", "sep", "·"));
      var sp2 = el("span");
      sp2.appendChild(el("strong", "", String(m.totalBiomas)));
      sp2.appendChild(document.createTextNode(m.totalBiomas === 1 ? " bioma" : " biomas"));
      met.appendChild(sp2);
    }
    if (m.totalEspeciais > 0) {
      met.appendChild(el("span", "sep", "·"));
      var sp3 = el("span");
      sp3.appendChild(el("strong", "", String(m.totalEspeciais)));
      sp3.appendChild(document.createTextNode(m.totalEspeciais === 1 ? " especial" : " especiais"));
      met.appendChild(sp3);
    }
    ed.appendChild(met);
    ed.appendChild(criarAcoesHero("btn-primario", "btn-secundario", false));
    grid.appendChild(ed);

    var fig = el("figure", "caderno-moldura");
    var fwrap = el("div", "caderno-foto-wrap");
    if (capaFoto) {
      var img = el("img");
      img.src = capaFoto.hd || capaFoto.thumb;
      img.alt = capaFoto.legenda || "Fotografia de capa";
      fwrap.appendChild(img);
    } else {
      var pv = el("div", "caderno-foto-vazia");
      var s1 = el("img", "vazia-simbolo logo-claro");
      s1.src = "assets/marca/ibirder_simbolo.svg";
      s1.alt = "";
      var s2 = el("img", "vazia-simbolo logo-escuro");
      s2.src = "assets/marca/ibirder_simbolo_escuro.svg";
      s2.alt = "";
      pv.appendChild(s1);
      pv.appendChild(s2);
      pv.appendChild(el("span", "", "Aguardando sua primeira foto"));
      fwrap.appendChild(pv);
    }
    fig.appendChild(fwrap);

    var leg = el("figcaption", "caderno-legenda");
    var legTxt = el("span", "caderno-legenda-texto");
    if (capaFoto) {
      if (capaFoto.origem === "personalizada") {
        legTxt.appendChild(el("strong", "", capaFoto.legenda));
        if (capaFoto.sub) legTxt.appendChild(document.createTextNode(" · " + capaFoto.sub));
      } else {
        legTxt.appendChild(el("strong", "", fmtNumero(capaFoto.numero)));
        legTxt.appendChild(document.createTextNode(" · " + capaFoto.legenda));
        if (capaFoto.cientifico) {
          legTxt.appendChild(document.createTextNode(" · "));
          legTxt.appendChild(el("span", "cientifico", capaFoto.cientifico));
        }
      }
      leg.appendChild(legTxt);
      if (capaFoto.badge) {
        leg.appendChild(el("span", capaFoto.badgeTipo === "capa" ? "selo-capa" : "selo-especial", capaFoto.badge));
      }
    } else {
      legTxt.textContent = "Capa editorial · Sem GPS";
      leg.appendChild(legTxt);
    }
    fig.appendChild(leg);
    grid.appendChild(fig);
    wrap.appendChild(grid);

    var rod = el("div", "capa-rodape-linha");
    rod.appendChild(el("span", "", m.totalEspecies + " de " + m.meta + " espécies · " + m.pct + "%"));
    rod.appendChild(el("span", "", "Privacidade ativa · Sem GPS"));
    wrap.appendChild(rod);

    sec.appendChild(wrap);
    return sec;
  }

  function renderVitrine(m, capaFoto) {
    var sec = el("section", "capa-vitrine" + (capaFoto ? "" : " sem-foto"));
    if (capaFoto) {
      var bg = el("img", "vitrine-fundo");
      bg.src = capaFoto.hd || capaFoto.thumb;
      bg.alt = capaFoto.legenda || "Fotografia de capa";
      sec.appendChild(bg);
      var scrim = el("div", "vitrine-scrim");
      scrim.setAttribute("aria-hidden", "true");
      sec.appendChild(scrim);
    }

    var camada = el("div", "vitrine-camada");
    var topo = el("header", "vitrine-topo");
    topo.appendChild(criarMarca("branco"));
    topo.appendChild(criarControlesTopo("btn-vitrine-fantasma"));
    camada.appendChild(topo);

    var rod = el("div", "vitrine-rodape");
    var bloco = el("div", "vitrine-bloco");
    bloco.appendChild(el("p", "vitrine-sub-topo", "Álbum de figurinhas"));
    bloco.appendChild(el("h1", "", dadosAlbum.titulo));
    bloco.appendChild(el("p", "vitrine-autor", dadosAlbum.autor ? ("Coleção de " + dadosAlbum.autor) : "Álbum online de aves"));
    var res = el("p", "vitrine-resumo");
    res.appendChild(el("strong", "", String(m.totalEspecies)));
    res.appendChild(document.createTextNode((m.totalEspecies === 1 ? " espécie" : " espécies") + " · " + m.pct + "% da meta"));
    var extra = textoExtraMetricas(m);
    if (extra) res.appendChild(document.createTextNode(" · " + extra));
    res.appendChild(document.createTextNode(" · Sem GPS"));
    bloco.appendChild(res);
    bloco.appendChild(criarAcoesHero("btn-foto-primario", "btn-foto-sec", false));
    rod.appendChild(bloco);

    if (capaFoto) {
      var cred = el("aside", "vitrine-credito");
      cred.setAttribute("aria-label", "Crédito da fotografia de capa");
      if (capaFoto.origem === "personalizada") {
        cred.appendChild(el("strong", "", capaFoto.legenda));
        cred.appendChild(el("span", "", capaFoto.sub || "Foto de capa"));
      } else {
        cred.appendChild(el("strong", "", capaFoto.legenda + " · " + fmtNumero(capaFoto.numero)));
        var sub = el("span");
        if (capaFoto.cientifico) sub.appendChild(el("span", "cientifico", capaFoto.cientifico));
        if (capaFoto.local) sub.appendChild(document.createTextNode((capaFoto.cientifico ? " · " : "") + capaFoto.local));
        cred.appendChild(sub);
      }
      rod.appendChild(cred);
    }

    camada.appendChild(rod);
    sec.appendChild(camada);
    return sec;
  }

  function renderColecionador(m, capaFoto) {
    var sec = el("section", "capa-colecionador");
    var topo = el("div", "colec-topo");
    topo.appendChild(criarControlesTopo());
    sec.appendChild(topo);

    var livro = el("div", "livro");
    var logoWrap = el("div", "logo-vert-wrap");
    var lv1 = el("img", "logo-vert logo-claro");
    lv1.src = "assets/marca/ibirder_lockup_vertical_sem_slogan_claro.svg";
    lv1.alt = "iBirder";
    var lv2 = el("img", "logo-vert logo-escuro");
    lv2.src = "assets/marca/ibirder_lockup_vertical_sem_slogan_escuro.svg";
    lv2.alt = "iBirder";
    logoWrap.appendChild(lv1);
    logoWrap.appendChild(lv2);
    logoWrap.appendChild(el("span", "logo-stamps", "Stamps"));
    livro.appendChild(logoWrap);

    var itensTriptico = [];
    var ordenadas = ordenarPorNumero(figurinhas);
    if (capaFoto && capaFoto.origem === "personalizada") {
      var itemCapa = { src: capaFoto.hd || capaFoto.thumb, comum: capaFoto.legenda, sci: capaFoto.sub || "Foto de capa" };
      if (ordenadas.length >= 2) {
        itensTriptico.push({ src: ordenadas[0].thumb || ordenadas[0].hd, comum: ordenadas[0].nome_comum || ordenadas[0].nome_cientifico || "Espécie", sci: ordenadas[0].nome_cientifico || "" });
        itensTriptico.push(itemCapa);
        itensTriptico.push({ src: ordenadas[1].thumb || ordenadas[1].hd, comum: ordenadas[1].nome_comum || ordenadas[1].nome_cientifico || "Espécie", sci: ordenadas[1].nome_cientifico || "" });
      } else {
        itensTriptico.push(itemCapa);
      }
    } else if (ordenadas.length > 0) {
      var listaOrd = ordenadas.slice();
      if (capaFoto && capaFoto.origem === "figurinha" && capaFoto.figurinha) {
        listaOrd = [capaFoto.figurinha].concat(listaOrd.filter(function (f) { return f.id !== capaFoto.figurinha.id; }));
      }
      listaOrd.slice(0, 3).forEach(function (fg) {
        itensTriptico.push({
          src: fg.thumb || fg.hd,
          comum: fg.nome_comum || fg.nome_cientifico || "Espécie",
          sci: fg.nome_cientifico || ""
        });
      });
    }

    if (itensTriptico.length > 0) {
      var trip = el("section", "triptico");
      trip.setAttribute("data-qtd", String(itensTriptico.length));
      trip.setAttribute("aria-label", "Destaques da coleção");
      itensTriptico.forEach(function (it) {
        var panel = el("figure", "painel-ave");
        panel.style.margin = "0";
        var iw = el("div", "painel-ave-img");
        var img = el("img");
        img.src = it.src;
        img.alt = it.comum;
        iw.appendChild(img);
        var leg = el("figcaption", "painel-ave-leg");
        leg.appendChild(el("span", "painel-ave-comum", it.comum));
        if (it.sci) leg.appendChild(el("span", "painel-ave-sci", it.sci));
        panel.appendChild(iw);
        panel.appendChild(leg);
        trip.appendChild(panel);
      });
      livro.appendChild(trip);
    }

    var cab = el("div", "cabeca");
    cab.appendChild(el("h1", "", dadosAlbum.titulo));
    cab.appendChild(el("p", "colec-sub", dadosAlbum.autor ? ("Álbum de figurinhas · Coleção de " + dadosAlbum.autor) : "Álbum de figurinhas de aves"));
    livro.appendChild(cab);

    livro.appendChild(criarAcoesHero("btn-primario", "btn-secundario", false));

    var rod = el("div", "linha-edicao");
    var r1 = el("span");
    r1.appendChild(el("strong", "", String(m.totalEspecies)));
    r1.appendChild(document.createTextNode(" de " + m.meta + " espécies (" + m.pct + "%)"));
    rod.appendChild(r1);
    var extra = textoExtraMetricas(m);
    if (extra) rod.appendChild(el("span", "", extra));
    rod.appendChild(el("span", "", "Sem GPS"));
    livro.appendChild(rod);

    sec.appendChild(livro);
    return sec;
  }

  function renderGaleria(m, capaFoto) {
    var sec = el("section", "capa-galeria");
    var faixa = el("div", "faixa-capa");
    var topo = el("header", "topo");
    topo.appendChild(criarMarca());
    topo.appendChild(criarControlesTopo());
    faixa.appendChild(topo);

    var miolo = el("div", "galeria-miolo");
    var left = el("div", "galeria-texto");
    left.appendChild(el("h1", "", dadosAlbum.titulo));
    left.appendChild(el("p", "autor", dadosAlbum.autor ? ("Coleção de " + dadosAlbum.autor) : "Álbum online de figurinhas de aves"));

    var prog = el("div", "galeria-progresso");
    var pt = el("span");
    pt.appendChild(el("strong", "", String(m.totalEspecies)));
    pt.appendChild(document.createTextNode(" de " + m.meta + " espécies"));
    prog.appendChild(pt);
    var trilha = el("div", "progresso-linha progresso-mini");
    trilha.setAttribute("role", "progressbar");
    trilha.setAttribute("aria-valuenow", String(m.pct));
    trilha.setAttribute("aria-valuemin", "0");
    trilha.setAttribute("aria-valuemax", "100");
    var bar = el("div", "progresso-barra");
    bar.style.width = m.pct + "%";
    if (m.totalEspecies > 0) bar.style.minWidth = "4px";
    trilha.appendChild(bar);
    prog.appendChild(trilha);
    prog.appendChild(el("span", "progresso-pct", m.pct + "%"));
    var extra = textoExtraMetricas(m);
    if (extra) prog.appendChild(el("span", "", extra));
    prog.appendChild(el("span", "", "Sem GPS"));
    left.appendChild(prog);
    miolo.appendChild(left);

    var right = el("div", "galeria-acoes-wrap");
    if (capaFoto) {
      var mini = el("figure", "galeria-miniatura-capa");
      var im = el("img");
      im.src = capaFoto.thumb || capaFoto.hd;
      im.alt = capaFoto.legenda || "Capa do álbum";
      mini.appendChild(im);
      mini.appendChild(el("figcaption", "", capaFoto.origem === "personalizada" ? ("Capa · " + capaFoto.legenda) : (fmtNumero(capaFoto.numero) + " · " + capaFoto.legenda)));
      right.appendChild(mini);
    }
    var acoes = criarAcoesHero("btn-primario", "btn-secundario", true);
    if (acoes.childNodes.length > 0) right.appendChild(acoes);
    miolo.appendChild(right);

    faixa.appendChild(miolo);
    sec.appendChild(faixa);
    return sec;
  }

  function renderCapa() {
    document.documentElement.setAttribute("data-capa", estiloAtual);
    var m = calcularMetricas();
    var capaFoto = resolverCapaFoto();
    capaEl.innerHTML = "";
    if (estiloAtual === "caderno") {
      capaEl.appendChild(renderCaderno(m, capaFoto));
    } else if (estiloAtual === "vitrine") {
      capaEl.appendChild(renderVitrine(m, capaFoto));
    } else if (estiloAtual === "colecionador") {
      capaEl.appendChild(renderColecionador(m, capaFoto));
    } else if (estiloAtual === "galeria") {
      capaEl.appendChild(renderGaleria(m, capaFoto));
    } else {
      capaEl.appendChild(renderMosaico(m, capaFoto));
    }
    atualizarBotaoTema();
  }

  function montarMenuCapa() {
    menuCapa.innerHTML = "";
    menuCapa.appendChild(el("div", "menu-capa-titulo", "Estilo da capa"));
    CAPAS.forEach(function (c) {
      var btn = el("button", "menu-capa-item");
      btn.type = "button";
      btn.setAttribute("role", "menuitemradio");
      btn.setAttribute("aria-checked", c.id === estiloAtual ? "true" : "false");
      var txt = el("span");
      txt.appendChild(el("strong", "", c.nome));
      txt.appendChild(el("small", "", c.desc));
      btn.appendChild(txt);
      btn.appendChild(el("span", "menu-capa-check", c.id === estiloAtual ? "✓" : ""));
      btn.addEventListener("click", function () {
        fecharMenuCapa(true);
        selecionarCapa(c.id, true);
      });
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
    var left = Math.min(window.innerWidth - w - 12, Math.max(12, rect.right - w));
    var top = Math.min(window.innerHeight - 160, rect.bottom + 8);
    menuCapa.style.left = left + "px";
    menuCapa.style.top = Math.max(12, top) + "px";
  }

  function alternarMenuCapa(btn) {
    if (!menuCapa.hidden) {
      fecharMenuCapa(false);
      return;
    }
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
    var btn = document.getElementById("btn-capa") || ultimoBtnCapa;
    if (btn) {
      btn.setAttribute("aria-expanded", "false");
      if (restaurarFoco && btn.focus) btn.focus();
    }
  }

  function selecionarCapa(novoEstilo, persistir) {
    estiloAtual = normCapa(novoEstilo);
    if (persistir) {
      storageSet("ibirder_stamps_capa", estiloAtual);
      storageSet("ibirder_stamps_capa_base", estiloPadraoAlbum);
    }
    renderCapa();
    var btn = document.getElementById("btn-capa");
    if (btn && btn.focus) btn.focus();
  }

  function renderFiltros() {
    filtrosEl.innerHTML = "";
    var biomas = {};
    var especiais = 0;
    figurinhas.forEach(function (f) {
      var b = f.local && f.local.bioma ? String(f.local.bioma).trim() : "";
      if (b) biomas[b] = (biomas[b] || 0) + 1;
      if (f.especial) especiais += 1;
    });
    var opcoes = [{ id: "todas", rotulo: "Todas (" + figurinhas.length + ")" }];
    Object.keys(biomas).sort().forEach(function (b) {
      opcoes.push({ id: "bioma:" + b, rotulo: b + " (" + biomas[b] + ")" });
    });
    if (especiais > 0) opcoes.push({ id: "especiais", rotulo: "Especiais (" + especiais + ")" });

    opcoes.forEach(function (op) {
      var btn = el("button", "aba" + (filtroAtivo === op.id ? " ativa" : ""), op.rotulo);
      btn.type = "button";
      btn.setAttribute("aria-pressed", filtroAtivo === op.id ? "true" : "false");
      btn.addEventListener("click", function () {
        filtroAtivo = op.id;
        renderFiltros();
        renderGrade();
      });
      filtrosEl.appendChild(btn);
    });
    buscaWrap.hidden = figurinhas.length < 6;
  }

  function aplicarFiltro() {
    var q = termoBusca.trim().toLowerCase();
    filtradas = figurinhas.filter(function (f) {
      if (filtroAtivo === "especiais" && !f.especial) return false;
      if (filtroAtivo.indexOf("bioma:") === 0) {
        var alvo = filtroAtivo.slice(6);
        var b = f.local && f.local.bioma ? String(f.local.bioma).trim() : "";
        if (b !== alvo) return false;
      }
      if (q) {
        var palheiro = [
          f.nome_comum || "",
          f.nome_cientifico || "",
          f.familia || "",
          f.local ? (f.local.bioma || "") : "",
          f.local ? (f.local.estado || "") : ""
        ].join(" ").toLowerCase();
        if (palheiro.indexOf(q) < 0) return false;
      }
      return true;
    });
  }

  function renderGrade() {
    grade.innerHTML = "";
    aplicarFiltro();
    contador.textContent = figurinhas.length + (figurinhas.length === 1 ? " figurinha" : " figurinhas");
    vazio.hidden = figurinhas.length > 0;
    btnSlideshow.hidden = figurinhas.length === 0;
    semRes.hidden = figurinhas.length === 0 || filtradas.length > 0;

    if (figurinhas.length === 0) return;

    filtradas.forEach(function (f) {
      var idxGlobal = figurinhas.indexOf(f);
      var card = el("button", "figurinha");
      card.type = "button";
      card.addEventListener("click", function () { abrirModal(idxGlobal); });

      var wrap = el("div", "foto-wrap");
      var img = el("img");
      img.src = f.thumb || f.hd;
      img.loading = "lazy";
      img.alt = f.nome_comum || f.nome_cientifico || "Ave";
      wrap.appendChild(img);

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

      card.appendChild(wrap);
      card.appendChild(leg);
      grade.appendChild(card);
    });

    if (filtroAtivo === "todas" && !termoBusca.trim()) {
      var slot = el("div", "cartao-vazio");
      var s1 = el("img", "vazia-simbolo logo-claro");
      s1.src = "assets/marca/ibirder_simbolo.svg";
      s1.alt = "";
      s1.setAttribute("aria-hidden", "true");
      var s2 = el("img", "vazia-simbolo logo-escuro");
      s2.src = "assets/marca/ibirder_simbolo_escuro.svg";
      s2.alt = "";
      s2.setAttribute("aria-hidden", "true");
      slot.appendChild(s1);
      slot.appendChild(s2);
      slot.appendChild(el("span", "vazia-num", fmtNumero(proximoNumero())));
      slot.appendChild(el("span", "vazia-texto", "Próxima figurinha da coleção"));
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
    if (ultimoFoco && ultimoFoco.focus) ultimoFoco.focus();
  }

  function atualizarSlide() {
    if (!figurinhas.length) return;
    indiceApres = (indiceApres + figurinhas.length) % figurinhas.length;
    var f = figurinhas[indiceApres];
    apresImg.src = f.hd || f.thumb;
    apresImg.alt = f.nome_comum || f.nome_cientifico || "Ave";
    apresNum.textContent = fmtNumero(f.numero);
    apresNome.textContent = f.nome_comum || f.nome_cientifico || "Espécie";
    apresSci.textContent = f.nome_cientifico || "";
    apresLocal.textContent = fmtLocal(f.local);
    apresContador.textContent = (indiceApres + 1) + " / " + figurinhas.length;
  }

  function pararTimerSlide() {
    if (timerSlide) {
      clearInterval(timerSlide);
      timerSlide = null;
    }
    apresPausa.textContent = "Reproduzir";
  }

  function iniciarTimerSlide() {
    pararTimerSlide();
    timerSlide = setInterval(function () {
      indiceApres += 1;
      atualizarSlide();
    }, 6000);
    apresPausa.textContent = "Pausar";
  }

  function abrirApresentacao(idx) {
    if (!figurinhas.length) return;
    ultimoFoco = document.activeElement;
    fecharMenuCapa(false);
    modal.hidden = true;
    indiceApres = idx || 0;
    atualizarSlide();
    apres.hidden = false;
    iniciarTimerSlide();
    if (apresPausa.focus) apresPausa.focus();
  }

  function fecharApresentacao() {
    pararTimerSlide();
    apres.hidden = true;
    if (ultimoFoco && ultimoFoco.focus) ultimoFoco.focus();
  }

  document.getElementById("btn-fechar").addEventListener("click", fecharModal);
  document.querySelector(".modal-fundo").addEventListener("click", fecharModal);
  document.getElementById("btn-ant").addEventListener("click", function () { abrirModal(indiceAtual - 1); });
  document.getElementById("btn-prox").addEventListener("click", function () { abrirModal(indiceAtual + 1); });
  btnSlideshow.addEventListener("click", function () { abrirApresentacao(0); });
  campoBusca.addEventListener("input", function () {
    termoBusca = campoBusca.value || "";
    renderGrade();
  });

  document.getElementById("apres-fechar").addEventListener("click", fecharApresentacao);
  document.getElementById("apres-ant").addEventListener("click", function () {
    indiceApres -= 1;
    atualizarSlide();
    if (timerSlide) iniciarTimerSlide();
  });
  document.getElementById("apres-prox").addEventListener("click", function () {
    indiceApres += 1;
    atualizarSlide();
    if (timerSlide) iniciarTimerSlide();
  });
  apresPausa.addEventListener("click", function () {
    if (timerSlide) pararTimerSlide();
    else iniciarTimerSlide();
  });

  document.addEventListener("click", function (ev) {
    if (!menuCapa.hidden && !menuCapa.contains(ev.target) && ev.target.id !== "btn-capa") {
      fecharMenuCapa(false);
    }
  });

  document.addEventListener("keydown", function (ev) {
    if (!menuCapa.hidden && ev.key === "Escape") {
      fecharMenuCapa(true);
      return;
    }
    if (!apres.hidden) {
      if (ev.key === "Escape") fecharApresentacao();
      else if (ev.key === "ArrowLeft") { indiceApres -= 1; atualizarSlide(); }
      else if (ev.key === "ArrowRight") { indiceApres += 1; atualizarSlide(); }
      else if (ev.key === " ") {
        ev.preventDefault();
        if (timerSlide) pararTimerSlide();
        else iniciarTimerSlide();
      }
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
  renderCapa();

  fetch("dados/album.json")
    .then(function (r) { return r.json(); })
    .then(function (dados) {
      dadosAlbum = dados || dadosAlbum;
      dadosAlbum.titulo = dados.titulo || capaEl.getAttribute("data-titulo") || "Meu álbum de aves";
      dadosAlbum.autor = dados.autor !== undefined ? dados.autor : (capaEl.getAttribute("data-autor") || "");
      figurinhas = Array.isArray(dados.figurinhas) ? dados.figurinhas : [];
      var padrao = (dados.capa && dados.capa.estilo) ? dados.capa.estilo : "mosaico";
      estiloAtual = resolverCapaInicial(padrao);
      renderCapa();
      renderFiltros();
      renderGrade();
    })
    .catch(function () {
      vazio.hidden = false;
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

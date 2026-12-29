# SPEC_TELA_INICIAL.md — Especificação Oficial da Tela Inicial do iBirder

> **status:** aprovado  
> **Data de aprovação:** 29/12/2026  
> **Versão de referência do app:** `APP_VERSION = "1.6"` (`core/config.py`)  
> **Mockup oficial de referência:** [`docs/mockups/mockup_a2_lateral.html`](./mockup_a2_lateral.html)  
> **Prévias validadas (`1280×720`):** [`docs/mockups/previews/a2_lateral.png`](./previews/a2_lateral.png) (repouso) e [`docs/mockups/previews/a2_lateral_hover.png`](./previews/a2_lateral_hover.png) (hover)  
> **Estilo base:** Vitrine fotográfica (`m3`) do iBirder Stamps (`modules/step8_stamps/stamps_web.py`)

---

## 1. Escopo e decisão aprovada

### 1.1 Decisão
Foi aprovada pelo mantenedor a **Proposta A2 — Coluna Lateral Editorial**, vencedora unânime (**10 votos de 10**) no painel comparativo de 5 agentes especializados + 5 personas leigas, seguida pelos refinamentos finais de tipografia, cards compactos, rodapé centralizado e polimento visual (`make-interfaces-feel-better`, `design-system` e `accessibility`).

| Proposta | Média Especialistas (5) | Média Leigos (5) | Média Geral (10) | Harmonia | Beleza | Usabilidade | Votos |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **A2 — Coluna Lateral Editorial (aprovada)** | **9,30** | **9,20** | **9,25** | **9,35** | **9,30** | **9,10** | **10/10** |
| A3 — Fita Flutuante Unificada (descartada) | 7,80 | 7,80 | 7,80 | 7,65 | 8,00 | 7,75 | 0/10 |
| A1 — Dock Inferior Minimalista (descartada) | 7,27 | 7,23 | 7,25 | 6,90 | 7,45 | 7,40 | 0/10 |

A composição **B — Dividida** (hero + grade 2×2 clara/escura) também foi descartada em favor da imersão fotográfica da A2, que preserva a gralha-azul inteira à direita.

### 1.2 Escopo
- **Inclui:** contrato visual, tokens, acessibilidade, interações, conteúdo e diretrizes de tradução para a futura implementação da **Tela Inicial (Hub)** do iBirder em PySide6 (`ui/`).
- **Fora de escopo desta entrega:** alterações em `ui/`, `core/`, `modules/`, banco SQLite, fluxos de publicação ou suíte de testes (`pytest`).

---

## 2. Identidade visual e design tokens

### 2.1 Ativos oficiais (100% locais)
- **Foto de capa:** `assets/stamps_capas/gralha.webp` (`object-fit: cover; object-position: 72% 30%;` em desktop, preservando bico, olhar, plumagem azul, pés no galho e cauda totalmente livres à direita).
- **Tipografia:** `assets/Figtree-VariableFont_wght.ttf` (`@font-face` `"Figtree"`, pesos `300 900`, `font-display: swap`).
- **Marca (`docs/marca.md`):**
  - Lockup sobre foto escura: `assets/marca/ibirder_lockup_horizontal_1cor_branco.svg` (`width: 176px`, mínimo `160px`, sem distorção, sombra ou contorno, área de proteção respeitada com `gap: 22px` antes do divisor vertical).
  - Favicon / símbolo: `assets/marca/ibirder_simbolo.svg`.
  - Slogan oficial: `"Identifique e organize suas fotos de aves"`.
- **Tom de voz:** direto, acolhedor, maiúscula apenas na primeira palavra, zero emojis e zero siglas técnicas visíveis (`EXIF`, `XMP`, `SQLite`, `BioCLIP`, `OAuth`, `API`, `Cloudflare`, `Darwin Core`) na superfície principal.

### 2.2 Camadas de *scrim* (`.vitrine-scrim`)
1. **Horizontal lateral:** `linear-gradient(90deg, rgba(8, 14, 13, 0.88) 0%, rgba(8, 14, 13, 0.72) 32%, rgba(8, 14, 13, 0.16) 58%, rgba(8, 14, 13, 0.0) 80%)`
2. **Vinheta superior direita (botão *Configurações*):** `radial-gradient(circle at 100% 0%, rgba(8, 14, 13, 0.42) 0%, rgba(8, 14, 13, 0.0) 28%)`
3. **Micro-gradiente inferior (créditos centralizados):** `linear-gradient(0deg, rgba(8, 14, 13, 0.72) 0%, rgba(8, 14, 13, 0.0) 11%)`

### 2.3 Tokens visuais sobre foto
| Papel | Valor no mockup | Uso |
| :--- | :--- | :--- |
| Fundo de segurança | `#0B1211` | Cor base enquanto a imagem carrega |
| Texto principal | `#FFFFFF` / `#F3F7F6` | `<h1>`, títulos dos cards, lockup |
| Slogan | `rgba(243, 247, 246, 0.94)` | Subtítulo abaixo do `<h1>` |
| Destaque teal (marca/ativo) | `#3BB8A8` | Borda esquerda `3px` do card principal |
| Destaque teal alto contraste | `#6EE7D8` | `v1.6`, ícone principal, foco visível `3px` |
| Card principal (fundo / borda) | `rgba(15, 38, 35, 0.68)` / `rgba(110, 231, 216, 0.28)` | *Identificar espécie* |
| Cards secundários (fundo / borda) | `rgba(11, 18, 17, 0.48)` / `rgba(255, 255, 255, 0.18)` | *Indexar*, *Publicar*, *Ajuda* |
| Luz especular interna | `inset 0 1px 0 rgba(255, 255, 255, 0.09)` | Cards secundários e *Configurações* |
| Luz especular principal | `inset 0 1px 0 rgba(110, 231, 216, 0.20)` | *Identificar espécie* |
| Sombra em camadas | `0 10px 26px -14px rgba(0,0,0,0.50), 0 1px 2px rgba(0,0,0,0.30)` | Cards e botão *Configurações* |
| Pílula da espécie (fundo / borda) | `rgba(11, 18, 17, 0.62)` / `rgba(255, 255, 255, 0.14)` | Canto inferior direito |

> **Observação sobre `core/temas.py` e `tests/test_temas.py`:** a suíte `tests/test_temas.py::test_interface_sem_cor_fixa` proíbe literais `#RRGGBB` em `ui/**/*.py` (exceto cores de dados do mapa). Na implementação PySide6, os tokens sobre foto acima devem ser declarados em `core/temas.py` ou `core/style_manager.py` (fora de `ui/`), garantindo compatibilidade integral com `StyleManager.estilizar` e `var(--token)`.

---

## 3. Estrutura da tela e contrato dos componentes

### 3.1 Landmarks e hierarquia (`1280×720`, zero scroll)
- **`<header>` (fora de `<main>`):**
  - Esquerda: `ibirder_lockup_horizontal_1cor_branco.svg` (`176px`) + divisor vertical (`gap: 22px`) + versão **`v1.6`** (`#6EE7D8`, `13px`, peso `600`, `tabular-nums`).
  - Direita: botão **Configurações** (`40px` de altura, borda `rgba(255, 255, 255, 0.34)`, *glass* escuro, engrenagem gira `28°` no hover em `200ms ease-out`, desativada em `prefers-reduced-motion`).
- **`<main>` (único, contendo `<h1>`):**
  - Coluna editorial esquerda (`max-width: 388px`), mantendo ampla folga até o bico da gralha-azul.
  - **`<h1>`:** `"Bem-vindo ao iBirder"` (`clamp(38px, 3.6vw, 48px)`, peso `700`, `line-height: 1.06`, `letter-spacing: -0.028em`, `text-wrap: balance`, `text-shadow: 0 2px 20px rgba(8, 14, 13, 0.42)`).
  - **Slogan:** `"Identifique e organize suas fotos de aves"` (`clamp(15.5px, 1.35vw, 17px)`, peso `500`, `rgba(243, 247, 246, 0.94)`, `text-shadow: 0 2px 20px rgba(8, 14, 13, 0.42)`).
  - **Pilha vertical dos 4 cards compactos** (`gap: 8px`, `min-height: 52px`, `padding: 10px 14px`, raio `12px`, badge do ícone concêntrico `8px`). Em repouso exibem **apenas ícone SVG + título (`15px`, peso `600`) + chevron `>`** (sem subtítulos internos nem `<kbd>` chamativos).
  - **Linha fixa de descrição abaixo do 4º card** (`#card-descricao-ativa`, `min-height: 40px`, `aria-live="polite"`):
    - **Em repouso:** totalmente **vazia** (`""`, `opacity: 0`) — nenhum texto instrutivo dispensável.
    - **Ao passar o mouse (`mouseenter`) ou focar (`focusin`) em um card:** surge suavemente (`opacity: 1`, `150ms ease-out`) exibindo a descrição do card correspondente, com **`0 px` de *layout shift***.
- **`<footer>` centralizado na base (fora de `<main>`):**
  - Posicionado em `bottom: clamp(16px, 2.2vh, 22px)`, centralizado horizontalmente (`font-size: 12px`, `text-shadow: 0 1px 6px rgba(8, 14, 13, 0.85)`):
  - Ícone SVG do GitHub (`14×14px`) + link **Repositório** (`https://github.com/KuriakinToscan/iBirder`, *hit area* expandida com `padding: 6px 8px; margin: -6px -8px;`) · **`GNU GPL v3`** · **`Kuriakin Humberto Toscan · 2026`**.
- **Pílula da espécie no canto inferior direito:**
  - `Gralha-azul · Cyanocorax caeruleus · Mata Atlântica` (fundo *glass* `rgba(11, 18, 17, 0.62)`, `backdrop-filter: blur(8px)`, borda `rgba(255, 255, 255, 0.14)`, `12px`).
  - Em `1280×720`, folga horizontal validada de **`100,7 px`** em relação ao rodapé centralizado.

### 3.2 Contrato dos 4 cards obrigatórios
| Ordem | Título | Atalho | Descrição exibida no hover/foco | Ação no app PySide6 |
| :---: | :--- | :---: | :--- | :--- |
| 1 *(principal)* | **Identificar espécie** | `1` | *"Abra ou arraste uma foto ou pasta para reconhecer a ave e gravar os dados."* | Abre o fluxo de identificação (Trilha / Mesa de luz); aceita `drag-and-drop` de arquivo |
| 2 | **Indexar imagens** | `Ctrl+I` / `2` | *"Organize e pesquise fotos já identificadas nas suas pastas."* | Abre `IndiceDialog` (`ui/dialogs/indice_dialog.py`) |
| 3 | **Publicar imagens** | `3` | *"Envie seus registros para o iBirder Stamps ou para o iNaturalist."* | Abre seletor de destino (*iBirder Stamps* / *iNaturalist*) |
| 4 | **Ajuda** | `F1` / `4` | *"Guia rápido, atalhos de teclado e verificação de conexões."* | Abre `ManualDialog` (`guia_do_usuario.md`) / diagnóstico |

### 3.3 Estados e interações
- **Padrão:** superfície *glass* discreta, apenas ícone + título + chevron `>`.
- **Hover:** borda e fundo suavemente reforçados, chevron desliza `3 px` à direita, card principal eleva `translateY(-1px)`, linha fixa abaixo do 4º card revela a descrição (`opacity: 1`).
- **Focus-visible:** `outline: 3px solid #6EE7D8; outline-offset: 3px;` (cards, botão *Configurações* e link *Repositório*).
- **Active (pressionado):** `transform: scale(0.985)` em `90ms ease-out`.
- **Drag-over (sobre *Identificar espécie*):** borda tracejada `#6EE7D8` e descrição `"Solte a foto para identificar."`.
- **Toast de feedback (no mockup):** posicionado no topo central, `role="status" aria-live="polite" aria-atomic="true"` apenas em `.toast-corpo`, com cancelamento de timer (`clearTimeout`) em `mostrarToast()`/`fecharToast()` e fechamento por `Esc`.

---

## 4. Critérios de aceite e validação realizada (Playwright)

- **Viewport `1280×720`:** `scrollWidth = 1280`, `scrollHeight = 720` (zero scroll vertical ou horizontal).
- **Assets e rede:** HTTP `200 OK` para `gralha.webp`, `Figtree-VariableFont_wght.ttf`, `ibirder_lockup_horizontal_1cor_branco.svg` e `ibirder_simbolo.svg`; zero erros de console e zero CDNs/scripts externos.
- **Comportamento dinâmico:** `desc_before = ''` (`opacity = 0`), `desc_after = 'Organize e pesquise fotos já identificadas nas suas pastas.'` (`opacity = 1`), `desc_y_shift = 0.0 px`, `gap_px = 100.7 px` entre rodapé centralizado e pílula da gralha-azul.
- **Higiene e segurança:** UTF-8 sem BOM, zero `innerHTML`, zero `transition: all`, zero `will-change: all`, `prefers-reduced-motion: reduce` ativo, `if (ev.repeat) return;` no teclado, `preventDefault()` em `Ctrl+I` e `F1`.
- **Responsividade:** em `< 760 px` a foto sobe acima da coluna com scrim vertical e empilhamento limpo de cards, créditos e pílula da espécie.

---

## 5. Diretrizes para tradução futura em PySide6 (`ui/`)

1. **Fundo e gradiente lateral:** `QWidget` customizado com `paintEvent` usando `QPainter` para desenhar `gralha.webp` (`KeepAspectRatioByExpanding`, âncora à direita para preservar bico e olhar ao estreitar a janela) + `QLinearGradient` / `QRadialGradient` reproduzindo as 3 camadas de `.vitrine-scrim`.
2. **Sem dependência de `backdrop-filter: blur`:** o QSS não oferece `blur` nativo confiável; usar fundos `rgba(...)` levemente mais densos sobre o gradiente escuro lateral + bordas `1px solid` e `border-left: 3px solid` no card principal.
3. **Sombras e elevação:** simular o *inset highlight* e profundidade via `QGraphicsDropShadowEffect` discreto apenas se não degradar fluidez em DPI alto, ou via bordas sutis em QSS.
4. **Largura fixa da coluna editorial:** limitar entre `340–400 px` (escalados por DPI) para impedir que os cards invadam o bico da ave ao redimensionar a janela.
5. **Reaproveitamento de fluxos existentes:** conectar diretamente a fila/seleção de foto e `drag-and-drop`, `_abrir_indice_fotos` (`Ctrl+I`), diálogos de publicação (`PublicarStampsDialog` / `PublicarINatDialog`), `ManualDialog` (`F1`) e `ApiSettingsDialog` (*Configurações*).

# SPEC_AJUDA_CONFIGURACOES.md — Especificação de Repaginação de Ajuda e Configurações (v2.0)

> **status:** aprovado  
> **Data:** 29/12/2026  
> **Versão de referência:** `APP_VERSION = "2.0"` (`core/config.py`)  
> **Worktree / branch paralela:** `feat/ajuda-config-v2` (base: `main`, `46f5e0c`)  
> **Documentos base:** [`SPEC.md`](../../SPEC.md), [`docs/mockups/SPEC_TELA_INICIAL.md`](./SPEC_TELA_INICIAL.md), [`docs/mockups/SPEC_MODULO_IDENTIFICACAO.md`](./SPEC_MODULO_IDENTIFICACAO.md)  
> **Mockups interativos (100% offline):** [`mockup_ajuda.html`](./mockup_ajuda.html) · [`mockup_configuracoes.html`](./mockup_configuracoes.html)

---

## 1. Objetivo e escopo

Alinhar as janelas de **Ajuda (`ManualUsuarioDialog`)** e **Configurações (`APISettingsDialog` + `PainelContaStamps`)** ao novo visual v2.0 da Tela Inicial A2 e do Módulo de Identificação (M1/M2/M3), atualizando também todo o **texto do guia do usuário e do passo a passo de nuvem**.

### Fora de escopo desta etapa (mockups)
- Nenhuma alteração em arquivos `.py`, `guia_do_usuario.md`, `manual_apis_nuvem.md` ou `assets/layouts/` antes da aprovação visual explícita dos mockups.
- Nenhuma mudança nos contratos de backend, pipeline de IA, gravação ExifTool, índice SQLite ou publicação Cloudflare.

---

## 2. Design system herdado da v2.0

### 2.1 Ativos locais (100% offline)
- **Tipografia:** `assets/Figtree-VariableFont_wght.ttf` (`"Figtree"`, pesos `300 900`), com `tabular-nums` em atalhos numéricos, contadores e versões.
- **Marca:**
  - Modo Escuro: `assets/marca/ibirder_lockup_horizontal_1cor_branco.svg`.
  - Modo Claro: `assets/marca/ibirder_lockup_horizontal_sem_slogan_claro.svg`.
  - **Zero emojis** na interface e no texto.
  - **Linguagem direta:** frases curtas e objetivas, sem tom promocional; usar *"álbum de fotos"* no lugar de *"álbum de figurinhas"* e *"exif da imagem"* quando descrever a leitura de metadados.

### 2.2 Tokens de cor calibrados (WCAG 2.2 AA — `core/temas.py`)
Herdados diretamente da paleta `clean` v2.0 em `core/temas.py`:

| Token (`core/temas.py`) | Escuro (*ardósia-mata*, padrão) | Claro (*off-white mineral*) | Uso principal |
| :--- | :---: | :---: | :--- |
| `--fundo` | `#161F1E` | `#E6EAE8` | Fundo externo / área de leitura |
| `--superficie` | `#1E2A28` | `#F2F5F3` | Cabeçalho, sidebar, cards, rodapé |
| `--superficie_alt` | `#263633` | `#E1E7E4` | Campos, badges neutros, blocos de código/tecla |
| `--borda` | `#344945` | `#B8C5BE` | Divisórias e contornos estruturais |
| `--borda_controle` | `#6E8883` | `#687A72` | Inputs, selects e botões secundários (≥ 3:1) |
| `--texto` | `#E6EEEC` | `#1C2624` | Títulos, corpo principal |
| `--texto_secundario` | `#B8CBC7` | `#42524E` | Descrições, subtítulos, rótulos |
| `--texto_suave` | `#9DB5B0` | `#4D5E59` | Notas discretas, metadados |
| `--principal_fundo` | `#3BB8A8` | `#0F766E` | Ação principal (*Entendido*, *Salvar configurações*) |
| `--principal_texto` | `#071412` | `#FFFFFF` | Texto sobre botão principal |
| `--foco` / `--link` | `#6EE7D8` | `#0B5E58` | Anel de foco (`3px`), links, destaque ativo |
| `--selecao` | `#1F3D39` | `#D3EAE6` | Item ativo da sidebar, card selecionado |
| `--sucesso_fundo` / `--sucesso_texto` | `#1A3A30` / `#6EE7B7` | `#D4EEDF` / `#14532D` | Banner de sucesso, status conectado |
| `--alerta_fundo` / `--alerta_borda` / `--alerta_texto` | `#3A2C10` / `#D99A2B` / `#FCD34D` | `#F5E6C4` / `#B45309` / `#713F12` | Notas importantes, avisos de privacidade |
| `--erro_fundo` / `--erro_texto` | `#3A2022` / `#F6A9A9` | `#F6DADA` / `#8B1F1F` | Erro de chave ou conexão |

> **Regra obrigatória:** na implementação PySide6, todos os estilos em `ui/**/*.py` devem usar exclusivamente `var(--token)` via `StyleManager.estilizar` / `StyleManager.definir_texto`, sem literais `#RRGGBB` (`tests/test_temas.py::test_interface_sem_cor_fixa`).

### 2.3 Tom de voz e vocabulário
- Português do Brasil, direto, acolhedor e técnico apenas onde necessário.
- Zero emojis na interface e nos guias.
- Evitar siglas técnicas na superfície quando houver termo claro (*"Gravar dados na foto"* em vez de *"Gravar EXIF/XMP"*); manter nomes técnicos apenas dentro de passos específicos de configuração ou notas de privacidade/diagnóstico.

---

## 3. Arquitetura — Janela de Ajuda (`ManualUsuarioDialog`)

- **Dimensão sugerida:** `1040×680` (responsiva sem scroll horizontal em `1280×720`).
- **Estrutura:** cabeçalho compacto (lockup + `v2.0` + título `Guia do usuário` + busca instantânea `/` + alternador de tema) → corpo em 2 colunas (sidebar fixa de `236px` + área de leitura editorial `max-width: 780px`) → rodapé fixo com ações de suporte.
- **8 seções navegáveis:**
  1. `inicio` — **Início rápido:** Tela Inicial (Hub), 4 ações principais, arrastar-e-soltar e fluxo em 4 passos.
  2. `identificacao` — **Identificação e layouts:** 3 layouts v2.0 (*Estúdio Fotográfico* padrão, *Trilha Fluida*, *Mesa de Luz Unificada*), certeza pela origem, busca manual (`Ctrl+K`), Google Lens, filtro Brasil/mundo (**~1.759 aves do Brasil / 11.168 no mundo**) e memória da IA local.
  3. `ficha` — **Ficha, mapa e sons:** WikiAves, taxonomia, conservação (Portaria MMA nº 148/2022, IUCN, CITES), mapa/biomas IBGE e vocalizações.
  4. `gravar` — **Gravar e índice de fotos:** gravação de dados no exif da imagem (incluindo GPS aproximado somente quando ausente), identificador único preservado (`iBirder > Arquivo > Id`), renomeação segura com preservação do nome original e **Índice de fotos processadas (`Ctrl+I`)** (já integrado).
  5. `stamps` — **iBirder Stamps:** criação do álbum online de fotos na Cloudflare em 3 passos, 5 estilos de capa, proteção de localização (Opção 1) e Taxonomia (45 ordens / 251 famílias). Inclui nota discreta sobre a publicação direta no iNaturalist temporariamente indisponível (aguardando registro do aplicativo).
  6. `nuvem` — **Nuvem (chaves):** conteúdo revisado de `manual_apis_nuvem.md` embutido na própria Ajuda (eliminando o diálogo cru separado), sem a informação defasada de *"965 espécies / ~230 no Brasil"*.
  7. `atalhos` — **Atalhos de teclado:** tabela estilizada com `<kbd>` atualizada para v2.0 (`1`–`4`, `F1`, `Ctrl+O`, `Ctrl+Shift+O`, `Ctrl+K`, `Ctrl+S`, `Ctrl+I`, `Alt+P`, `Esc`).
  8. `privacidade` — **Privacidade e problemas:** tabela clara do que sai do computador + soluções acionáveis para problemas comuns.
- **Barra de suporte e créditos no rodapé:** à esquerda `Verificar atualizações`, `Copiar diagnóstico`, `Abrir pasta de logs`; ao centro, empilhados em 3 linhas: logo GitHub + link `Repositório`, `Kuriakin H. Toscan - 2026` e `Licença GNU GPL v3`; à direita o botão principal `Entendido`.
- **Contrato futuro em Python:** `ManualUsuarioDialog(parent=None, secao_inicial="inicio", on_verificar_atualizacoes=None, on_copiar_diagnostico=None, on_abrir_logs=None)`.

---

## 4. Arquitetura — Janela de Configurações (`APISettingsDialog`)

- **Dimensão sugerida:** `1040×680` (responsiva sem scroll horizontal em `1280×720`).
- **Estrutura:** cabeçalho compacto (título `Configurações` + subtítulo discreto + alternador de prévia `Escuro / Claro`) → corpo em 2 colunas (sidebar fixa de `220px` + pilha de seções em cards com rolagem vertical suave) → rodapé fixo (`Cancelar` / `Salvar configurações` + nota de prévia em tempo real).
- **4 seções na sidebar:**
  1. `aparencia` — **Aparência:**
     - Card *Modo*: controle segmentado (`Escuro`, `Claro`, `Igual ao Windows`).
     - Card *Layout da tela de identificação*: **3 cartões lado a lado** (*Estúdio Fotográfico* com selo `Padrão`, *Trilha Fluida*, *Mesa de Luz Unificada*) com novas miniaturas em `assets/layouts/`.
     - Card *Movimento*: checkbox `Animações nas transições` (removendo menção ao layout legado *Foco*).
     - *Nota sobre paletas:* na v2.0 a interface adota a paleta unificada (`clean`: Escuro *ardósia-mata* / Claro *off-white mineral*), suprimindo o seletor de 6 paletas da tela de Configurações. `core/temas.py` mantém as paletas legadas apenas por compatibilidade com `config.json` antigos e `tests/test_temas.py`.
  2. `identificacao` — **Identificação:**
     - Card *IA local e região*: checkbox `Fotos sem GPS: considerar só aves do Brasil`.
     - Card *Memória da IA local*: checkbox `Aprender com as fotos que eu gravar`, contador legível e botão secundário `Zerar memória` (confirmação inline ou diálogo nativo).
     - Card *Atualizações*: checkbox `Avisar quando houver nova versão do iBirder (verifica uma vez por dia)`.
  3. `nuvem` — **Integrações em nuvem:**
     - Card *Chaves opcionais*: campos `Token iNaturalist (opcional)` e `Chave Google Vision (opcional)` com alternância mostrar/ocultar, botão `Testar chaves`, **banner inline de diagnóstico** (sem emojis, substituindo `QMessageBox` cru) e link `Como obter essas chaves? (abrir na Ajuda)` apontando para `ManualUsuarioDialog(secao_inicial="nuvem")`.
  4. `stamps` — **iBirder Stamps:**
     - `PainelContaStamps` reorganizado em **3 cards numerados**: *1. Criar conta e chave*, *2. Conectar conta e endereço do álbum* e *3. Capa e privacidade* (5 estilos de capa, fotos padrão vs. 1–3 fotos próprias, legenda, `Não aparecer em buscadores`, `Proteger localização de espécies ameaçadas`), mais ação *Criar ou atualizar álbum no servidor*.
- **Contratos preservados:**
  - `APISettingsDialog(parent=None, aba_inicial=0)` aceitando `0..3` e `"stamps"`.
  - Prévia imediata de modo e layout com reversão integral no `reject()`.
  - Atributos testados preservados: `painel_stamps`, `chk_sem_gps_brasil`, `chk_memoria`, `chk_animacoes`, `chk_atualizacoes`, `input_inat`, `input_google`, `btn_zerar_memoria`, `btn_test`, `btn_save`, `btn_cancel`.

---

## 5. Correções de conteúdo identificadas e aplicadas nos mockups

| Local anterior | Problema corrigido | Novo texto (v2.0) |
| :--- | :--- | :--- |
| `guia_do_usuario.md` | Listava 6 layouts legados (`Trilha`, `Cartões`, `Mesa de luz`, `Foco`, `Completo`, `Compacto`). | Substituído pelos 3 layouts v2.0 (`Estúdio Fotográfico`, `Trilha Fluida`, `Mesa de Luz Unificada`). |
| `guia_do_usuario.md` | `iBirder Stamps` e `Índice de fotos` marcados como branches separadas (e título duplicado). | Documentados como recursos integrados da v2.0, sem menção a branches. |
| `guia_do_usuario.md` | `Publicar no iNaturalist` exibido como botão ativo na barra principal. | Nota discreta informando que está temporariamente indisponível aguardando registro do aplicativo. |
| `manual_apis_nuvem.md` | Informava modelo antigo (*"965 espécies / ~230 no Brasil"*). | Corrigido para **11.168 espécies (~1.759 com registro no Brasil)**. |
| `manual_dialog.py` / `api_settings_dialog.py` / guias | Uso de emojis (`⚙`, `✅`, `❌`, `★`) e slogan antigo no cabeçalho do manual. | Zero emojis; lockup oficial da marca e vocabulário consistente com v2.0. |
| `api_settings_dialog.py` | `chk_animacoes` citava *"gaveta da ficha no Foco"*. | Atualizado para *"Animações suaves nas transições de interface"*. |
| `api_settings_dialog.py` | Miniaturas ausentes para `estudio`, `trilha_fluida`, `mesa_luz_unificada`. | Miniaturas vetoriais nos mockups; gerar PNGs em `assets/layouts/` na Fase 3. |

---

## 6. Critérios de aceite dos mockups

- [ ] 100% offline (zero CDNs, zero scripts externos, apenas ativos locais em `assets/`).
- [ ] Harmonia visual direta com `mockup_a2_lateral.html` e `mockup_id_m1_estudio.html`.
- [ ] Alternância funcional **Escuro (padrão) ↔ Claro** com lockup correto e contraste WCAG 2.2 AA.
- [ ] Sem scroll horizontal em `1280×720` em todas as seções e em ambos os modos.
- [ ] Zero emojis e zero erros de layout nas prévias PNG em `docs/mockups/previews/`.

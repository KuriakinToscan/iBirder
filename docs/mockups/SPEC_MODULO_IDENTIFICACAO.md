# SPEC_MODULO_IDENTIFICACAO.md — Especificação da Repaginação do Módulo de Identificação de Aves

> **status:** aprovado  
> **Data de aprovação:** 29/12/2026  
> **Versão de referência do app:** `APP_VERSION = "1.6"` (`core/config.py`)  
> **Documentos base:** [`SPEC.md`](../../SPEC.md), [`docs/marca.md`](../marca.md), [`docs/mockups/SPEC_TELA_INICIAL.md`](./SPEC_TELA_INICIAL.md)  
> **Contratos de código:** [`ui/estado_identificacao.py`](../../ui/estado_identificacao.py), [`ui/layouts/base.py`](../../ui/layouts/base.py), [`core/rotulo_certeza.py`](../../core/rotulo_certeza.py)  
> **Referência estética direta:** Proposta A2 aprovada — [`docs/mockups/mockup_a2_lateral.html`](./mockup_a2_lateral.html)

---

## 1. Visão geral e decisões aprovadas

### 1.1 Objetivo
Unificar e repaginar o **Módulo de Identificação de Aves** do iBirder em uma única experiência moderna, limpa, acessível e configurável, com continuidade estética direta em relação à Tela Inicial A2 (aprovada em 29/12/2026).

### 1.2 Decisões já aprovadas pelo mantenedor (29/12/2026)
- **`status: aprovado`** em 29/12/2026 (mockups HTML aprovados como referência oficial; pronto para implementação em PySide6 mediante autorização).
- **Versão de referência:** `APP_VERSION = "1.6"`.
- **Unificação e seleção de layouts:** substituir os **6 layouts legados** (`trilha`, `cartoes`, `mesa_luz`, `foco`, `completo`, `compacto`) pelos **3 novos layouts modernos**, selecionáveis pelo usuário em **Configurações**:
  - **M1 — Estúdio Fotográfico (`estudio` — PADRÃO)**
  - **M2 — Trilha Fluida (`trilha_fluida`)**
  - **M3 — Mesa de Luz Unificada (`mesa_luz_unificada`)**
- **Tema padrão:** **Modo Escuro suavizado (*ardósia-mata*)** como padrão na abertura, com alternância funcional e imediata para **Modo Claro suavizado (*off-white mineral*)**.
- **Stack inalterada:** Python 3.12 + PySide6 (Qt 6 Widgets, WebEngine/WebChannel para mapa, Multimedia para áudio), sem novas dependências externas.

### 1.3 Fora de escopo nesta entrega documental
- Qualquer alteração em `ui/`, `core/`, `modules/` ou `tests/` (será executada na etapa de implementação em PySide6).
- Mudanças no pipeline de IA (`step1_identity`), raspagem WikiAves (`step2_biology`), gravação ExifTool (`step6_persistence`), publicação iNaturalist (`step7_publicacao`) ou iBirder Stamps (`step8_stamps`).
- Migração de banco SQLite (`feat/indice-fotos-processadas`) ou varredura de pastas em segundo plano (`jqqr52`).

---

## 2. Design System compartilhado com a Tela Inicial A2

### 2.1 Ativos oficiais (100% locais e offline)
- **Tipografia:** `assets/Figtree-VariableFont_wght.ttf` (`@font-face` `"Figtree"`, pesos `300 900`, `font-display: swap`). Usar `tabular-nums` em percentuais, contadores de fila, coordenadas e datas.
- **Marca (`docs/marca.md`):**
  - **Modo Escuro:** `assets/marca/ibirder_lockup_horizontal_1cor_branco.svg`.
  - **Modo Claro:** `assets/marca/ibirder_lockup_horizontal_sem_slogan_claro.svg`.
  - **Regras:** largura mínima `160 px` no lockup horizontal (abaixo disso usar `assets/marca/ibirder_simbolo.svg` / `_16`); área de proteção igual à altura do `"i"`; sem distorcer, girar, aplicar sombra, contorno ou alterar cores da ave.
  - **Alto contraste:** usar versão de 1 cor conforme `core/marca.py`.

### 2.2 Tokens de cor calibrados — Escuro suavizado (*ardósia-mata*) e Claro suavizado (*off-white mineral*)
Paletas recalibradas para reduzir o contraste extremo (evitando preto quase puro no escuro e branco ofuscante no claro), mantendo **100% de conformidade WCAG 2.2 AA** verificada matematicamente:

| Token / Papel | Escuro suavizado (padrão) | Claro suavizado | Uso principal |
| :--- | :---: | :---: | :--- |
| Fundo da janela (`--fundo`) | `#161F1E` | `#E6EAE8` | Base geral da aplicação |
| Superfície (`--superficie`) | `#1E2A28` | `#F2F5F3` | Cards, painéis, barra superior, gavetas |
| Superfície alternativa (`--superficie_alt`) | `#263633` | `#E1E7E4` | Áreas internas, cabeçalhos, chips neutros |
| Borda estrutural (`--borda`) | `#344945` | `#B8C5BE` | Divisórias e contornos de painéis |
| Borda de controle (`--borda_controle`) | `#6E8883` (`3,32–4,41:1`) | `#687A72` (`3,63–4,14:1`) | Inputs, botões secundários, selects (≥ 3:1) |
| Texto principal (`--texto`) | `#E6EEEC` (`10,74–14,26:1`) | `#1C2624` (`12,39–14,15:1`) | Títulos, nomes científicos/populares, corpo |
| Texto secundário (`--texto_secundario`) | `#B8CBC7` (`7,48–8,75:1`) | `#42524E` (`6,57–7,51:1`) | Descrições auxiliares, rótulos de campo |
| Texto suave (`--texto_suave`) | `#9DB5B0` (`5,83–7,74:1`) | `#4D5E59` (`5,47–6,25:1`) | Metadados discretos, placeholders, timestamps |
| Destaque / ação principal (`--principal_fundo`) | `#3BB8A8` (`6,07:1`) | `#0F766E` (`4,99:1`) | Botão *Gravar na foto*, estado ativo, etapa atual |
| Destaque alto contraste / foco (`--foco` / `--link`) | `#6EE7D8` (`7,89–9,94:1`) | `#0B5E58` (`6,05–6,94:1`) | Anel de foco (`3px`), links, hover de destaque |
| Seleção / fundo de destaque (`--selecao`) | `#1F3D39` | `#D3EAE6` | Item ativo da fila, candidata selecionada |
| Texto sobre ação principal (`--principal_texto`) | `#071412` (`7,70:1`) | `#FFFFFF` (`5,47:1`) | Rótulo do botão primário teal |
| Alerta — fundo / texto / borda | `#3A2C10` / `#FCD34D` (`9,41:1`) / `#D99A2B` | `#F5E6C4` / `#713F12` (`7,02:1`) / `#B45309` | Estado *Inconclusiva*, conservação (`NT`), avisos |

> **Regra obrigatória — `core/temas.py` e `tests/test_temas.py::test_interface_sem_cor_fixa`:**  
> A suíte `tests/test_temas.py::test_interface_sem_cor_fixa` **proíbe literais `#RRGGBB` em `ui/**/*.py`** (exceção exclusiva para `CORES_DE_DADO` em `ui/widgets/map_widget.py`).  
> Na implementação PySide6, todos os tokens acima devem ser definidos em **`core/temas.py`** (fora de `ui/`), com validação automática de contraste (mínimo 4,5:1 para texto normal, 3:1 para controles/foco e 7:1 na paleta Alto contraste), e consumidos exclusivamente via `var(--token)` através de `StyleManager.estilizar` / `StyleManager.definir_texto`.

### 2.3 Tom de voz e linguagem da interface
- Português do Brasil, direto, acolhedor, maiúscula apenas na primeira palavra.
- **Zero emojis** na interface.
- **Zero siglas técnicas na superfície principal:** não exibir `BioCLIP`, `SQLite`, `EXIF`, `XMP`, `OAuth`, `API`, `Cloudflare` nem `Darwin Core` fora de dicas (`tooltip`), configurações avançadas ou relatórios técnicos.
- **Vocabulário padronizado:**
  - Gravação: **"Gravar dados na foto"** (em vez de *"Gravar EXIF/XMP"*).
  - Certeza pela origem (alinhado a `core/rotulo_certeza.py`):
    - **"Confirmada pela nuvem"** (com percentual inteiro ao lado, ex.: `94% · Confirmada pela nuvem`).
    - **"Sugestão da nuvem a conferir"** (quando Google Vision ou iNaturalist < `0.70`; Google Vision sem percentual).
    - **"Sugestão local"** / **"Sugestão a conferir"** (origem local >= `0.30`; definir na revisão de copy qual texto final prevalece sobre `rotulo_certeza.py`).
    - **"Só até o nível de gênero/família/ordem"** (quando parar acima de espécie).
    - **"Inconclusiva"** (origem local < `0.30` ou sem espécie definida).
  - Nome do modelo de IA fica apenas no `tooltip` (conforme `html_certeza()`).

---

## 3. Estrutura de pastas e arquivos impactados (planejamento futuro)

```text
docs/mockups/
├── SPEC_MODULO_IDENTIFICACAO.md   # Este documento (rascunho)
├── mockup_id_m1_estudio.html      # Proposta M1 (a criar após revisão)
├── mockup_id_m2_trilha.html       # Proposta M2 (a criar após revisão)
└── mockup_id_m3_mesaluz.html      # Proposta M3 (a criar após revisão)

core/                              # Alteração futura (pós-aprovação)
├── temas.py                       # Tokens escuro/claro alinhados à A2
├── config.py                      # Preferência de modo escuro padrão e migração dos 6 layouts legados
└── rotulo_certeza.py              # Alinhamento opcional de rótulo local ("Sugestão local" vs "a conferir")

ui/                                # Alteração futura (pós-aprovação)
├── janela_principal.py            # Navegação Hub A2 <-> Módulo de Identificação
├── estado_identificacao.py        # Contrato preservado (ver Seção 4.3)
├── widgets/                       # Componentes reaproveitados (palco_foto, painel_fila, cartao_candidata, map_widget, audio_player, busca_especies)
└── layouts/
    └── base.py                    # Paineis e encadear_tab preservados; consolidação da experiência única
```

---

## 4. Jornada unificada, contrato dos painéis e estados

### 4.1 Barra superior comum (persistente em todo o módulo)
Ordem da esquerda para a direita:
1. **`← Início`**: retorna à Tela Inicial A2 (se `estado.tem_trabalho_nao_gravado()` for verdadeiro, pede confirmação antes de descartar).
2. **Logo oficial iBirder**: lockup branco (escuro) ou claro (claro), conforme `core/marca.py`.
3. **Busca rápida de espécie (`Ctrl+K`)**: abre `busca_especies` para identificação manual com ou sem foto aberta.
4. **Alternador Claro / Escuro**: alterna imediatamente entre os tokens de Modo Escuro (padrão) e Modo Claro, preservando o estado atual da foto, fila e painel aberto.
5. **Configurações**: abre configurações do aplicativo (incluindo preferências de visualização/densidade do módulo unificado e chaves de nuvem).

### 4.2 Etapas da jornada e preservação integral de `Paineis` (`ui/layouts/base.py`)

| Etapa da jornada | Painéis de `Paineis` preservados | Requisitos funcionais e visuais |
| :--- | :--- | :--- |
| **1. Escolher / Fila** | `fila`, `foto` | Área de *drag-and-drop* (foto única ou pasta), botão para selecionar pasta/arquivos, tira ou grade com status visual por item: **`✓ Gravada`**, **ativa** (borda/seleção teal), **pendente** e **erro**. Exibe contador na fila (ex.: `1 de 5`). |
| **2. Identificando** | `foto`, `identificacao` | Estado de carregamento claro e informativo (sem travar a janela, com feedback textual de progresso) enquanto a identificação local e a confirmação na nuvem executam em segundo plano. |
| **3. Conferir** | `foto`, `referencia`, `identificacao`, `cartoes`, `btn_lens`, `btn_fonte` | Comparação lado a lado (ou alternável em janelas estreitas) **Sua foto × Referência** com zoom/tela cheia na foto e link *Abrir fonte da imagem de referência* (`btn_fonte`). Rótulo de certeza pela origem (`94% · Confirmada pela nuvem`). Até **3 candidatas** (`MAXIMO_CANDIDATAS = 3`) com foto de referência, nome comum, nome científico, percentual e botão **`"É esta"`** (dispara `confirmar()` → `especie_confirmada`). Estado **Inconclusiva** com destaque de alerta e atalho direto para **busca manual**. Botão **Google Lens** (`btn_lens`). |
| **4. Conhecer a ave** | `descricao`, `etimologia`, `taxonomia`, `conservacao`, `mapa`, `geo`, `sons`, `buscas` | Descrição (WikiAves), etimologia, taxonomia hierárquica (**ordem, família, gênero, espécie**), conservação (**MMA / IUCN / CITES** com badges semânticos), mapa/localização + bioma (**Leaflet/OSM sem inversão de tiles no Modo Escuro** — filtro CSS/inversão nunca deve ser aplicado à camada de tiles do mapa), player de vocalizações (`audio_player`) e links externos (**WikiAves, eBird, Google**). Quando parar em táxon superior (gênero/família/ordem), respeitar `_iniciar_etapas_taxon_superior`: ocultar/não chamar WikiAves, IUCN, listas MMA/CITES e vocalizações. |
| **5. Gravar e publicar** | `btn_gravar`, `btn_stamps`, `btn_nova` *(+ `btn_publicar` suprimido por enquanto)* | Ação principal teal: **Gravar na foto** (`btn_gravar`). Ação secundária de publicação: **Publicar iBirder Stamps** (`btn_stamps`). **Pular / Próxima foto** (`Alt+P`) e **Nova identificação** (`btn_nova`, com folga mínima `FOLGA_NOVA = 24 px`). *Nota:* o botão **iNaturalist** fica suprimido na barra principal por enquanto (aguardando registro do `INAT_APP_ID`). |

> **Nota sobre o mapa no Modo Escuro:** os controles, cartões e popups ao redor do mapa adotam tokens escuros, mas os **tiles do OpenStreetMap não devem ser invertidos por filtro CSS** (preservar legibilidade cartográfica, rios, estradas e cores de vegetação). A sobreposição de biomas/pinos mantém contraste adequado sobre o mapa.

### 4.3 Contrato da máquina de estados (`ui/estado_identificacao.py`)
A experiência unificada consome diretamente `EstadoIdentificacao` sem alterar sua interface pública:
- **Constantes de etapa:** `SEM_FOTO`, `IDENTIFICANDO`, `CONFERIR`, `INCONCLUSIVA`, `GRAVADA`, `ERRO`.
- **Atributos:** `etapa`, `caminho`, `nome_cientifico`, `confianca`, `manual`, `mensagem_erro`, `candidatas` (`[(nome_cientifico, confianca_0_1), ...]`, até `MAXIMO_CANDIDATAS = 3`), `confirmada`.
- **Sinais:** `etapa_alterada(str)`, `alterado()`, `especie_confirmada(str)`.
- **Métodos preservados:** `conectar(orchestrator)`, `identificacao_concluida(dados)`, `identificacao_com_erro(mensagem)`, `foto_aberta(caminho)`, `especie_digitada(nome_cientifico)`, `confirmar()`, `tem_trabalho_nao_gravado()`, `gravada(caminho)`, `limpar(manter_foto)`.
- **Função utilitária preservada:** `candidatas_da_identificacao(dados, nome_escolhido, limite=3)`.

### 4.4 Os 4 estados obrigatórios de interface
| Estado | Etapas `EstadoIdentificacao` | Comportamento esperado na UI |
| :--- | :--- | :--- |
| **Vazio** | `SEM_FOTO` | Convite limpo para arrastar foto/pasta ou escolher arquivo; busca manual (`Ctrl+K`) acessível; ações de gravar e publicar desabilitadas com dica clara. |
| **Carregando** | `IDENTIFICANDO` | Indicador animado sutil (respeitando `prefers-reduced-motion` / config `animacoes`), foto aberta visível no palco, fila interativa e mensagem em linguagem simples (*"Analisando sua foto..."*). |
| **Erro acionável em PT-BR** | `ERRO` (ou `INCONCLUSIVA` / falha parcial) | Mensagem clara sem jargão técnico, explicando causa provável e ação imediata (*Tentar novamente*, *Escolher espécie manualmente*, *Pular foto* ou *Abrir Configurações*). Falha apenas no WikiAves **não** bloqueia gravação nem demais painéis. |
| **Sucesso** | `GRAVADA` (e `confirmada == True`) | Badge `✓ Gravada` na fila e no cabeçalho do registro; feedback discreto de confirmação; destaque para *Publicar iBirder Stamps* e *Próxima foto*. |

### 4.5 Ordem de foco (`encadear_tab`) e atalhos
- Preservar a ordem lógica definida em `ui/layouts/base.py::encadear_tab(p)`:  
  `cabecalho → fila → foto → btn_lens → referencia → btn_fonte → identificacao → cartoes → buscas → descricao → etimologia → taxonomia → conservacao → mapa → geo → sons → btn_nova → btn_publicar → btn_stamps → btn_gravar`.
- Atalhos mínimos: `Ctrl+K` (busca rápida de espécie), `Alt+P` (pular / próxima foto), `Esc` (fechar busca, modal, zoom ou toast), `Enter`/`Espaço` (ativar botão ou selecionar candidata focada).

---

## 5. Dados reais de protótipo (100% offline)

Todos os mockups usam exclusivamente imagens locais já existentes em `assets/stamps_capas/`, sem chamadas externas ou CDNs.

### 5.1 Item principal aberto (estado `CONFERIR`)
| Campo | Valor de protótipo |
| :--- | :--- |
| Imagem local | `assets/stamps_capas/gralha.webp` |
| Nome do arquivo exibido | `IMG_4821.JPG` |
| Espécie identificada | *Cyanocorax caeruleus* (Gralha-azul · Azure Jay) |
| Origem / certeza | `94% · Confirmada pela nuvem` |
| Taxonomia | Ordem `Passeriformes` · Família `Corvidae` · Gênero `Cyanocorax` · Espécie `C. caeruleus` |
| Conservação | MMA `NT` · IUCN `NT` (Quase ameaçada) · CITES — (não listada) |
| Local / bioma | `Canela, RS` · `Mata Atlântica` |
| Top-3 candidatas | 1. *Cyanocorax caeruleus* (94%) · 2. *Cyanocorax chrysops* (4%) · 3. *Cyanocorax cyanomelas* (2%) |

### 5.2 Fila de 5 fotos (imagens reais de `assets/stamps_capas/`)
| # | Arquivo de imagem | Status na fila | Observação |
| :---: | :--- | :--- | :--- |
| 1 | `gralha.webp` | Ativa (`CONFERIR`) | Item principal detalhado na seção 5.1 (`IMG_4821.JPG`). |
| 2 | `tucano.webp` | `✓ Gravada` | Dados de exemplo offline (marcar explicitamente como ilustrativos no mockup). |
| 3 | `papagaio.webp` | Pendente | Dados de exemplo offline na fila. |
| 4 | `sabia.webp` | Pendente | Dados de exemplo offline na fila. |
| 5 | `saira.webp` | Erro / Inconclusiva (para testar estado) | Permite demonstrar o estado *erro acionável / inconclusiva* diretamente no mockup. |

> **Nota de rigor factual:** apenas os metadados de `gralha.webp` (*Cyanocorax caeruleus*, `Corvidae`, `Passeriformes`, `NT`, `Mata Atlântica`, `Canela, RS`) estão especificados como registro completo nesta versão. Os nomes de arquivo de câmera, datas e percentuais das outras 4 miniaturas são **dados ilustrativos de protótipo** e não devem ser tratados como registros científicos reais.

---

## 6. Decisão sobre os 3 layouts (painel de 10 agentes + mantenedor)

Após o painel comparativo com **5 especialistas + 5 leigos** (média geral: **M1 `8,40`** · 4 votos; **M3 `7,81`** · 4 votos e líder entre especialistas com `8,38` e agilidade `8,75`; **M2 `7,45`** · 2 votos entre iniciantes e 60+), o mantenedor decidiu **implementar os 3 layouts** substituindo os 6 legados, com troca em **Configurações**:
- **M1 — Estúdio Fotográfico (`mockup_id_m1_estudio.html`) — PADRÃO.** Ajustes já incorporados: remoção da busca `Ctrl+K` duplicada na aba *Identificação* e borda de controle (`--border-ctrl`) no botão **Pular**.
- **M2 — Trilha Fluida (`mockup_id_m2_trilha.html`) — opção guiada em 4 etapas.**
- **M3 — Mesa de Luz Unificada (`mockup_id_m3_mesaluz.html`) — opção de produtividade para lotes.**

---

## 7. Critérios de aceite

### 7.1 Design, acessibilidade e responsividade
- [ ] Harmonia visual direta com a Tela Inicial A2 (`mockup_a2_lateral.html`): mesma família tipográfica Figtree, lockups oficiais, paleta teal/verde-escuro e linguagem clean sem emojis.
- [ ] Conformidade **WCAG 2.2 AA**: contraste >= `4,5:1` para texto normal e >= `3:1` para texto grande, bordas de controle e foco; anel `:focus-visible` nítido (`3px solid #6EE7D8` no escuro / equivalente no claro); suporte a `prefers-reduced-motion: reduce`.
- [ ] Viewport **`1280×720` sem scroll horizontal** (`scrollWidth <= 1280`) nos modos Escuro e Claro e em todos os estados.
- [ ] Alternância funcional **Modo Escuro (padrão) ↔ Modo Claro** preservando legibilidade, contraste e lockup correto da marca.
- [ ] Mapa **OSM/Leaflet sem inversão de tiles no Modo Escuro**.

### 7.2 Higiene técnica, segurança e contratos
- [ ] Mockups 100% offline: zero CDNs, zero scripts externos, uso apenas de ativos locais em `assets/`.
- [ ] Zero `innerHTML`, zero `transition: all`, zero `will-change: all`, UTF-8 sem BOM, `if (ev.repeat) return;` em atalhos de teclado.
- [ ] Compatibilidade integral com `EstadoIdentificacao`, `Paineis`, `barra_acoes` (`FOLGA_NOVA = 24 px`) e `encadear_tab(p)`.
- [ ] Na futura implementação PySide6: **`tests/test_temas.py` 100% verde**, com **zero literais `#RRGGBB` em `ui/**/*.py`** (exceção apenas para `CORES_DE_DADO` em `map_widget.py`).
- [ ] Privacidade e segurança: nenhuma credencial/token visível; respeito à confirmação antes de descartar trabalho não gravado (`tem_trabalho_nao_gravado()`); preservação da política de proteção GPS Opção 1 em espécies ameaçadas ao acionar *Publicar no iBirder Stamps*.

---

## 8. Dúvidas em aberto (para validação antes da implementação PySide6)

1. **Rótulo de origem local:** padronizar em *"Sugestão local"* (proposto neste SPEC) ou manter *"Sugestão a conferir"* (atual em `core/rotulo_certeza.py`)?
2. **Migração de usuários antigos:** ao remover os 6 layouts legados, qual estratégia de mensagem/migração aplicar quando `config.json` contiver `layout` (`trilha`, `cartoes`, `mesa_luz`, `foco`, `completo`, `compacto`, `guiado`, `mesa`, `quadro`)?
3. **Nível de configurabilidade da experiência única:** quais preferências ficam visíveis em *Configurações* (ex.: posição/recolhimento da fila, mostrar/ocultar ficha detalhada, densidade compacta/confortável)?
4. **Destino de `btn_stamps` em caso de desconexão:** manter **Publicar iBirder Stamps** sempre visível com indicação de configuração pendente (abrindo o guia de 3 passos)? *(O botão do iNaturalist fica suprimido por enquanto até o registro do `INAT_APP_ID`.)*

---

## 9. Quebra de tarefas técnicas

| # | Tarefa | Artefato / Módulo alvo | Responsável | Dependência |
| :---: | :--- | :--- | :--- | :--- |
| 1 | Revisar e validar este `SPEC_MODULO_IDENTIFICACAO.md` (resolver dúvidas da Seção 8) | `docs/mockups/SPEC_MODULO_IDENTIFICACAO.md` | Mantenedor + `agente-demandante` | — |
| 2 | Construir os 3 mockups HTML offline (**M1 Estúdio**, **M2 Trilha Fluida**, **M3 Mesa de Luz Unificada**) com dados reais e 4 estados | `docs/mockups/mockup_id_m{1,2,3}_*.html` | `agente-interface` | Tarefa 1 |
| 3 | Validar acessibilidade, `1280×720`, modos Claro/Escuro e higiene de código dos mockups (Playwright/axe) | Relatório de avaliação visual/técnica | `agente-auditor` | Tarefa 2 |
| 4 | Executar painel comparativo de **10 agentes (5 especialistas + 5 leigos)** e consolidar proposta vencedora | Decisão em `SPEC_MODULO_IDENTIFICACAO.md` (`status: aprovado`) | Mantenedor + `agente-demandante` | Tarefa 3 |
| 5 | Atualizar tokens escuro/claro alinhados à A2 e migração de config/rotulagem (somente após aprovação) | `core/temas.py`, `core/config.py`, `core/rotulo_certeza.py` | `agente-logica` | Tarefa 4 |
| 6 | Implementar a experiência unificada em PySide6 preservando `Paineis`, `EstadoIdentificacao` e `encadear_tab` | `ui/janela_principal.py`, `ui/layouts/`, `ui/widgets/` | `agente-interface` | Tarefa 5 |
| 7 | Auditar ausência de cor fixa em `ui/`, contraste WCAG, regressão de layouts/fila e smoke-test | `tests/test_temas.py`, `tests/test_estilo.py`, `tests/test_diagramacao.py`, `main.py --smoke-test` | `agente-auditor` | Tarefa 6 |

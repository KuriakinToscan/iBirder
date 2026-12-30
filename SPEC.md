# SPEC.md — Especificação Técnica de Desenvolvimento do iBirder

> **Versão do aplicativo:** `APP_VERSION = "2.0"` (`core/config.py` na `main`)  
> **Repositório:** `https://github.com/KuriakinToscan/iBirder.git`  
> **Branch de referência deste documento:** `main` local em `3308ca3` (29/12/2026 — iBirder v2.0 implementado), com histórico da `ibirder-stamps` (`962b512`) e menção a `origin/main` (`fcadcf12`, 10/12/2026).  
> **Última revisão:** 29/12/2026

Este documento é a especificação técnica consolidada e agnóstica de IA do projeto **iBirder**. Qualquer agente de IA (Antigravity, Claude Code, Codex, Gemini, ChatGPT etc.) ou desenvolvedor humano deve respeitar rigorosamente os contratos de dados, restrições de arquitetura e convenções definidos aqui.

---

## 1. Visão geral, stack e licenciamento

### 1.1 Objetivo
Aplicativo desktop (Windows 10/11, 64 bits) para identificação assistida de aves por fotografia, contextualização biológica/geográfica/taxonômica/conservacionista, gravação de metadados científicos na imagem e publicação opcional (iNaturalist e iBirder Stamps).

### 1.2 Stack principal
- **Linguagem e UI:** Python 3.12 + PySide6 (Qt 6: Widgets, WebEngine/WebChannel para mapa, Multimedia para áudio).
- **IA local:** BioCLIP (`imageomics/bioclip`, ViT-B/16 zero-shot) convertido para LiteRT INT8 dinâmico (`ai-edge-litert`).
- **Imagem e metadados:** Pillow (leitura reduzida, pré-processamento, WebP, EXIF/GPS/XMP em leitura rápida) + **ExifTool** embarcado (`assets/exiftool/exiftool.exe`, escrita segura de tags).
- **Raspagem controlada (etapa 2):** Selenium + Google Chrome local (`modules/step2_biology/wiki_scraper.py`) para contornar Cloudflare do WikiAves.
- **Mapas e geografia:** Leaflet embarcado + OpenStreetMap + Nominatim + polígonos de biomas do IBGE (`Geo/biomas.geojson`).
- **Publicação web e nuvem:** API v1 do iNaturalist (OAuth 2.0 com PKCE) e Cloudflare Workers Static Assets Direct Upload REST API (sem Node.js, Wrangler ou Git).
- **Persistência local (branch paralela `feat/indice-fotos-processadas`):** SQLite com modo WAL (`BASE_DIR/indice_fotos.db`).
- **Build e distribuição:** PyInstaller (`ibirder.spec`) + Inno Setup 6 (`instalador_ibirder.iss`) + GitHub Actions.

### 1.3 Licenciamento
- **Código-fonte:** GNU GPL v3.
- **Marca (`assets/marca/`, guia em `docs/marca.md`):** todos os direitos reservados, uso livre para referência ao projeto (`assets/marca/LICENCA.md`). Não integra a GPL.
- **Componentes e ativos de terceiros:**
  - ExifTool (Artistic/GPL), Leaflet (BSD-2), PySide6/Qt (LGPL).
  - Modelo BioCLIP (`assets/models/LICENCA_BIOCLIP.txt`): MIT.
  - Modelo MobileNetV2 "Birds V1" (apenas referência de avaliação, fora do instalador): Apache 2.0.
  - Ícones de famílias do iBirder Stamps (`assets/stamps_familias/`, branch `ibirder-stamps`): `alchaincyf/huashu-bird-sticker` sob **CC BY 4.0** (ilustrações geradas por IA, redimensionadas em 200 px sem EXIF/XMP/GPS); exceção: `Mohoidae.svg` (domínio público / CC0 1.0 / GPL v3). Ver `assets/stamps_familias/LICENCA.md`.

### 1.4 Ambiente de execução e convenções
- **Idioma:** textos de interface, comentários, commits e documentação em português do Brasil.
- **Segredos:** `config.json` nunca é versionado; o modelo é `config.example.json`. Chaves são mascaradas em logs via `core/logger.py`.
- **Ambiente de testes reais (Windows):** ambiente conda **`ibirder-teste`** (`python=3.12` + `requirements.txt`), usado para testes dependentes de rede/Cloudflare bloqueados em datacenter (`tools/testar_wikiaves.py`, `tools/testar_stamps.py`, `tools/avaliar_identificacao.py`, `tools/avaliar_memoria.py`). Não remover sem solicitação explícita do usuário.

---

## 2. Arquitetura geral e pipeline

```text
main.py
├── core/
│   ├── config.py               # APP_VERSION, carga/gravação atômica, LAYOUTS_RENOMEADOS
│   ├── paths.py                # APP_DIR, BASE_DIR, TEMP_DIR
│   ├── logger.py               # rotação e mascaramento de segredos
│   ├── http.py                 # cliente HTTP compartilhado
│   ├── processos.py            # execução sem janela cmd (CREATE_NO_WINDOW)
│   ├── instancia_unica.py      # QLocalServer (desligado em --smoke-test)
│   ├── model_manager.py        # download/checagem SHA-256 do BioCLIP
│   ├── catalogo_especies.py    # eBird embarcado + nomes pt-BR (aves_registradas_brasil.csv)
│   ├── fotos_referencia.py     # cache de default_photo do iNaturalist (temp/candidatas/)
│   ├── memoria_ia.py           # cache Tip-Adapter sem treino (BASE_DIR/memoria_ia.npz)
│   ├── fila_fotos.py           # fila sem Qt (lista, tira, grade)
│   ├── temas.py / marca.py     # tokens paleta × modo + SVGs da marca
│   ├── style_manager.py        # QSS/HTML com var(--token) + recoloração de SVGs
│   ├── rotulo_certeza.py       # rótulo textual de certeza pela origem
│   ├── inat_oauth.py           # OAuth 2.0 + PKCE (http://127.0.0.1:8913/callback)
│   ├── verificacao_versao.py   # consulta diária à última Release no GitHub
│   ├── diagnostico_apis.py     # diagnóstico de chaves
│   └── autoteste.py            # --smoke-test (inclui _stamps na branch ibirder-stamps)
├── core/ (apenas na branch feat/indice-fotos-processadas — pendente de merge)
│   ├── leitor_exif.py          # EXIF/XMP/registro/Stamps/iNat/SHA-256 via Pillow
│   ├── indice_fotos.py         # SQLite WAL (BASE_DIR/indice_fotos.db)
│   └── varredura_indice.py     # varredura incremental em background
├── core/ (apenas na branch origin/claude/project-thread-jqqr52 — pendente de merge)
│   └── varredura_pastas.py     # varredor de fotos novas em subpastas (Ctrl+Shift+F)
├── core/orchestrator.py        # orquestração paralela das etapas 2..6
├── modules/
│   ├── step1_identity/         # bioclip.py, hierarquia.py, preprocessamento.py, id_worker.py
│   ├── step2_biology/          # wiki_scraper.py (getTaxonsJSON.php -> /wiki/<wid>)
│   ├── step3_geography/        # geo_analyst.py (IBGE), listas_conservacao.py (MMA/CITES/BR)
│   ├── step4_vocalization/     # gravações iNaturalist (M4A/MP3/WAV)
│   ├── step5_taxonomy/         # ebird_taxonomy.py + iNaturalist
│   ├── step6_persistence/      # exif_manager.py, registro_ibirder.py
│   ├── step7_publicacao/       # publicação iNaturalist (API v1)
│   └── step8_stamps/           # (branch ibirder-stamps) álbum Cloudflare Workers Static Assets
└── ui/
    ├── janela_principal.py     # criação única dos painéis (Paineis) e troca de layout
    ├── estado_identificacao.py # máquina de estados da identificação + candidatas
    ├── custom_widgets.py       # ImageCardWidget, carregar_pixmap (limite 4096 px)
    ├── dialogs/                # api_settings, exif_config, publicar_inat, publicar_stamps,
    │                           # registro, location, manual, vocal_detail
    │                           # (+ indice_dialog na branch feat/indice-fotos-processadas)
    │                           # (+ varredura_dialog na branch origin/claude/project-thread-jqqr52)
    ├── widgets/                # cabecalho, audio_player, map_widget, busca_especies,
    │                           # cartao_candidata, painel_fila, palco_foto, componentes_layout,
    │                           # painel_conta_stamps (branch ibirder-stamps)
    └── layouts/                # base, trilha, cartoes, mesa_luz, foco, completo, compacto
```

### 2.1 Fluxo de execução do pipeline
1. **Etapa 1 (`step1_identity`):** abre JPEG via `draft` (lado maior ≥ 896 px) e estica para `224x224` sem recorte/borda; cópia de nuvem em `1024 px` JPEG 85 preservando proporção. Roda BioCLIP com trava `_interpreter_lock`. Com chave de nuvem configurada, sempre confirma no iNaturalist e, se necessário, Google Vision. Acima de espécie (gênero/família/ordem), o orquestrador **não** chama WikiAves, IUCN, listas MMA/CITES nem vocalizações (`_iniciar_etapas_taxon_superior`).
2. **Etapas 2 a 5 (paralelas):** WikiAves (`step2`), geografia/conservação/endemismo (`step3`), vocalizações próximas (`step4`) e taxonomia/eBird (`step5`). Falha no WikiAves não bloqueia gravação nem outras etapas.
3. **Etapa 6 (`step6_persistence`):** gravação Darwin Core, hierarquia `iBirder|*`, tags Windows e opcionalmente renomeação (`NomeComum_aaaammdd`) com preservação de nome original e registro em `renomeacoes.csv`.
4. **Etapa 7 (`step7_publicacao`):** publicação opcional no iNaturalist (`POST /observations` + `POST /observation_photos` com **id numérico**; UUID retorna 422). Requer registro do app e preenchimento de `INAT_APP_ID`.
5. **Etapa 8 (`step8_stamps`, branch `ibirder-stamps`):** geração local do álbum estático (`BASE_DIR/stamps/`) e publicação incremental via Cloudflare Workers Static Assets Direct Upload REST API.

### 2.2 Temas e layouts (`core/temas.py`, `ui/layouts/`)
- **Paletas × modo:** `offwhite`, `clean`, `classico`, `gralha`, `sabia`, `contraste` × (`sistema`, `claro`, `escuro`). Contraste mínimo obrigatório de 4,5:1 (7:1 em Alto contraste), validado em `tests/test_temas.py`.
- **Proibição de cor fixa em `ui/`:** usar `var(--token)` via `StyleManager.estilizar` / `StyleManager.definir_texto`. Exceção: cores de dados do mapa.
- **Layouts ativos (6):** `trilha` (padrão de instalação nova), `cartoes`, `mesa_luz`, `foco`, `completo` (padrão se `config.json` antigo não possuir `"layout"`), `compacto`.
- **Migração de IDs antigos (`LAYOUTS_RENOMEADOS` em `core/config.py`):** `guiado → trilha`, `mesa → mesa_luz`, `quadro → mesa_luz`.
- **Controles de layout (`_Controle*`):** sempre conectar sinais de estado/fila a métodos, nunca a lambdas (`_desligar_controles` apaga os controles antes de montar outro layout).

### 2.3 Tela inicial aprovada (Hub — Coluna Lateral Editorial)
- **Status:** **implementada na `main`** (`46f5e0c`, 29/12/2026; ajustes finais em `30e3cb0`).
- **Referências oficiais:** [`docs/mockups/SPEC_TELA_INICIAL.md`](docs/mockups/SPEC_TELA_INICIAL.md), [`docs/mockups/mockup_a2_lateral.html`](docs/mockups/mockup_a2_lateral.html) e prévias `1280×720` em `docs/mockups/previews/a2_lateral.png` (repouso) e `a2_lateral_hover.png` (hover).
- **Diretriz visual:** estilo *Vitrine fotográfica* (`m3`) do iBirder Stamps com `assets/stamps_capas/gralha.webp` ocupando a tela inteira e a ave totalmente livre à direita (`object-position: 72% 30%`); logo branco oficial (`176px`) + `v2.0` à esquerda; botão *Configurações* no topo direito; `<h1>` *"Bem-vindo ao iBirder"* + slogan oficial; **4 cards compactos** na coluna esquerda (apenas ícone + título + chevron `>` em repouso, com linha fixa de descrição abaixo da lista que surge no hover/foco com `0 px` de *layout shift*): **Identificar espécie** (`1`, principal com borda esquerda `#3BB8A8` e *drag-and-drop*), **Indexar imagens** (`Ctrl+I`/`2`), **Publicar imagens** (`3`) e **Ajuda** (`F1`/`4`); rodapé centralizado (`[GitHub] Repositório · GNU GPL v3 · Kuriakin Humberto Toscan · 2026`) e pílula `Gralha-azul · Cyanocorax caeruleus · Mata Atlântica` no canto inferior direito.
- **Tradução PySide6:** `ui/telas/tela_inicial.py` usa `QPainter` com gradiente lateral e recorte da foto ancorado à direita; tokens centralizados em `core/temas.py` (sem literais `#RRGGBB` em `ui/`, preservando `tests/test_temas.py`).

### 2.4 Módulo de identificação repaginado (M1, M2 e M3)
- **Status:** **implementado na `main`** (`46f5e0c`, 29/12/2026; miniaturas reais em `assets/layouts/` no commit `12136d5`).
- **Referências oficiais:** [`docs/mockups/SPEC_MODULO_IDENTIFICACAO.md`](docs/mockups/SPEC_MODULO_IDENTIFICACAO.md), [`docs/mockups/mockup_id_m1_estudio.html`](docs/mockups/mockup_id_m1_estudio.html) (**M1 — padrão**), [`docs/mockups/mockup_id_m2_trilha.html`](docs/mockups/mockup_id_m2_trilha.html) (**M2**) e [`docs/mockups/mockup_id_m3_mesaluz.html`](docs/mockups/mockup_id_m3_mesaluz.html) (**M3**).
- **Decisão de layouts:** os 6 layouts legados foram substituídos pelos **3 novos layouts**, selecionáveis pelo usuário em *Configurações*:
  - **M1 — Estúdio Fotográfico (`estudio`, padrão):** palco amplo à esquerda + toggle *Foto única* ↔ *Comparar com referência*, painel direito em abas (*Identificação*, *Ficha*, *Local e Sons*), busca `Ctrl+K` única no topo e barra inferior de fila + ações.
  - **M2 — Trilha Fluida (`trilha_fluida`):** assistente limpo em 4 passos no topo (*Foto*, *Conferir*, *Conhecer*, *Gravar*).
  - **M3 — Mesa de Luz Unificada (`mesa_luz_unificada`):** estação contínua em 3 colunas (fila vertical filtrável + comparação lado a lado + painel direito com abas e ações fixas).
- **Paletas calibradas (WCAG 2.2 AA verificado):** **Escuro suavizado (*ardósia-mata*, padrão)** (`#161F1E` / `#1E2A28` / `#263633`, `#3BB8A8` / `#6EE7D8`) e **Claro suavizado (*off-white mineral*)** (`#E6EAE8` / `#F2F5F3` / `#E1E7E4`, `#0F766E` / `#0B5E58`).
- **Ações de conclusão:** botão **iNaturalist** suprimido temporariamente (aguardando registro do `INAT_APP_ID`); botão de publicação renomeado para **`Publicar iBirder Stamps`**.

### 2.5 Telas de Ajuda e Configurações repaginadas (v2.0)
- **Status:** **implementadas na `main`** (`3308ca3`, 29/12/2026).
- **Referências oficiais:** [`docs/mockups/SPEC_AJUDA_CONFIGURACOES.md`](docs/mockups/SPEC_AJUDA_CONFIGURACOES.md), [`docs/mockups/mockup_ajuda.html`](docs/mockups/mockup_ajuda.html), [`docs/mockups/mockup_configuracoes.html`](docs/mockups/mockup_configuracoes.html) e as 10 prévias `1280×720` em `docs/mockups/previews/` (`ajuda_*.png` e `config_*.png`).
- **Ajuda (`ui/dialogs/manual_dialog.py`):** cabeçalho v2.0 (lockup + `v2.0` + busca instantânea `/` + alternador Claro/Escuro), sidebar com 8 seções, renderização de `guia_do_usuario.md` em `QTextBrowser` com suporte a tabelas Markdown e CSS 100% em `var(--token)`, e rodapé em 3 colunas com ações de suporte à esquerda (*Verificar atualizações*, *Copiar diagnóstico*, *Abrir pasta de logs*), créditos centralizados empilhados (`GitHub · Repositório` / `Kuriakin H. Toscan - 2026` / `Licença GNU GPL v3`) e *Entendido* à direita.
- **Configurações (`ui/dialogs/api_settings_dialog.py`):** navegação lateral em 4 seções (*Aparência*, *Identificação*, *Integrações em nuvem*, *iBirder Stamps*) sobre `_PilhaSecoes` (compatível com `QTabWidget`), **seletor de 6 paletas suprimido na UI** (paleta unificada `clean`; `core/temas.py` mantém as legadas por compatibilidade), modo segmentado, 3 cartões de layout v2.0 (`estudio`, `trilha_fluida`, `mesa_luz_unificada`), banner inline de teste de chaves (sem emojis), link direto para a seção `nuvem` da Ajuda e prévia/rollback no `reject()`.
- **Textos e testes:** `guia_do_usuario.md` e `manual_apis_nuvem.md` revisados sem emojis, sem menção a branches, com alcance corrigido do BioCLIP (11.168 / ~1.759 no Brasil), *álbum de fotos*, leitura no *exif da imagem*, identificador único `iBirder > Arquivo > Id`, e cobertura em `tests/test_ajuda_config_v2.py`.

---

## 3. Contratos de dados

### 3.1 Configuração local (`BASE_DIR/config.json`)
Gravação atômica via arquivo temporário + `os.fsync` + `os.replace`. Leitura com `utf-8-sig`. JSON ilegível é renomeado para `config.json.corrompido(-N)` (sem sobrescrever chaves).

Chaves definidas em `core/config.py` e/ou `config.example.json`:
- **Operação geral:** `pular_pergunta_atalho` (bool), `modo_operacao` (`"online"|"offline"|null`), `lembrar_modo` (bool), `verificar_atualizacoes` (bool), `ultima_verificacao_versao` (str), `versao_ignorada` (str).
- **APIs de identificação/áudio:** `xc_api_key`, `inat_api_token` (JWT 24 h), `google_vision_api_key`.
- **Publicação iNaturalist (step7):** `inat_oauth_token`, `inat_app_id`, `inat_licenca_observacao` (padrão `"CC-BY"`).
- **iBirder Stamps (step8, branch `ibirder-stamps`):** `cloudflare_api_token`, `cloudflare_account_id`, `cloudflare_account_name`, `cloudflare_subdomain`, `stamps_nome_album` (padrão `"ibirder-stamps"`), `stamps_titulo_album` (padrão `"Meu álbum de aves"`), `stamps_autor`, `stamps_noindex` (bool, padrão `true`), `stamps_ocultar_municipio_ameacadas` (bool, padrão `true`), `stamps_capa_estilo` (padrão `"mosaico"`), `stamps_capa_legenda` (str).
- **IA local / menor táxon / memória:** `ia_sem_gps_brasil` (bool, padrão `true`), `ia_menor_taxon` (bool, padrão `true`), `ia_limiares_rank` (`{"especie": 0.90, "genero": 0.90, "familia": 0.90, "ordem": 0.95}`), `ia_temperatura` (float, padrão `1.0`), `inat_limiar_especie` (float, padrão `0.70`), `inat_limiar_ancestral` (float, padrão `0.80`), `ia_memoria` (bool, padrão `true`; `ia_memoria_alfa`/`ia_memoria_beta` opcionais, provisórios `5` e `20`).
- **Aparência e janela:** `tema` (paleta, padrão `"offwhite"`), `modo` (`"sistema"|"claro"|"escuro"`, padrão `"sistema"`), `animacoes` (bool, padrão `true`), `layout` (padrão `"trilha"` em instalação nova; `"completo"` em config legado sem a chave).

> **Observação:** as chaves de alerta de boot (`mostrar_alerta_boot_api`, `mostrar_alerta_iucn`, `mostrar_alerta_ebird`) permanecem aceitas em `config.example.json` para compatibilidade.

### 3.2 Metadados EXIF/XMP e tags `iBirder|*`
- **Darwin Core obrigatórios (ExifTool):** estrutura `Taxon` (`XMP-dwc:TaxonScientificName`, `XMP-dwc:TaxonFamily`, `XMP-dwc:TaxonRank`, `XMP-dwc:IdentificationQualifier`). **Nunca** usar `XMP-dwc:ScientificName` (ignorada em silêncio pelo ExifTool).
- **Tags hierárquicas:** `iBirder|Taxonomia|<Rank>|<Valor>`, `iBirder|Geografia|...`, `iBirder|Conservacao|...`, `iBirder|Arquivo|NomeOriginal|<nome>`.
- **Tags preservadas na regravação (`EXIFManager._gerar_comandos`):**
  - `iBirder|Publicacao|iNaturalist|<id>` (`main` + todas as branches derivadas).
  - `iBirder|Publicacao|iBirderStamps|<id>` (branch `ibirder-stamps`; rótulo `"Álbum iBirder Stamps"` em `registro_ibirder.py`).
  - `iBirder|Arquivo|Id|<uuid4>` (branch `feat/indice-fotos-processadas`, pendente de merge).

### 3.3 IA local, menor táxon e memória da IA
- **BioCLIP:** manifesto `assets/models/bioclip_modelo.json` (bytes + SHA-256), Release de pré-lançamento `modelo-bioclip-1` (nunca sobrescrever; modelo novo = novo `MODELO_RELEASE`). 11.168 espécies (eBird + Brasil; 1.759 marcadas do Brasil). Arquivos: `bioclip_imagem_int8d.tflite`, `bioclip_textos.npy`, `bioclip_especies.txt`, `bioclip_info.json`.
- **Menor táxon (`modules/step1_identity/hierarquia.py`):** soma de probabilidades por gênero/família/ordem, temperatura `p^(1/T)` e decisão em cascata. Limiares **provisórios** (`0.90`/`0.90`/`0.90`/`0.95`, `T=1.0`, `inat_limiar_especie=0.70`, `inat_limiar_ancestral=0.80`) aguardando recalibração no `ibirder-teste`.
- **Memória da IA (`core/memoria_ia.py`):** `BASE_DIR/memoria_ia.npz` (isolado por Release do modelo), até 50 fotos/espécie e 20.000 no total. Apenas espécie confirmada entra. Bônus nos logits: `alfa * max(exp(-beta * (1 - cos)))`, com `alfa=5`, `beta=20` **provisórios**.

### 3.4 Listas de conservação embarcadas (`assets/conservacao/`)
- `lista_nacional_aves_mma2022.csv` (Portaria MMA nº 148/2022, com `inat_id`). Subespécie só casa com subespécie.
- `cites_aves.csv` (Checklist Species+, com sinônimos).
- `aves_registradas_brasil.csv` (iNaturalist `place_id=6878`, inclui `nome_popular` e `nomes_alternativos` pt-BR; 1.753/1.759 espécies com nome em 28/11/2026).

---

## 4. Especificação técnica — iBirder Stamps (`modules/step8_stamps/`, branch `ibirder-stamps`)

> **Status:** implementado na branch `ibirder-stamps` (`4f378da0`, 7 commits à frente de `origin/main`, pendente de merge).

### 4.1 Módulos
- `modules/step8_stamps/cloudflare_client.py`: cliente REST Cloudflare Workers Static Assets (sem Qt).
- `modules/step8_stamps/stamps_album.py`: gerador local do álbum, otimização WebP, lógica de GPS Opção 1, conservação, selos especiais, capas e montagem do bundle em memória (sem Qt).
- `modules/step8_stamps/stamps_web.py`: templates HTML5 + CSS3 + JS do álbum estático (5 capas, 5 visões, lightbox, slideshow, busca WAI-ARIA 1.2).
- `modules/step8_stamps/mapa_biomas.py`: polígonos SVG simplificados dos 6 biomas terrestres brasileiros (gerados de `Geo/biomas.geojson`, sem `shapely` em runtime).
- `modules/step8_stamps/familias_catalogo.py`: carregador offline de `assets/stamps_familias/catalogo.json` e dos ícones de famílias.
- `modules/step8_stamps/stamps_worker.py`: workers `QThread` (`VerificarContaStampsWorker`, `ProvisionarStampsWorker`, `PublicarStampsWorker`).
- `ui/widgets/painel_conta_stamps.py`: guia reutilizável de 3 passos (conta/chave, conexão/subdomínio, estilo/fotos de capa).
- `ui/dialogs/publicar_stamps_dialog.py`: `DialogoConfigurarStamps` e `DialogoPublicarStamps`.
- `tools/testar_stamps.py`: diagnóstico real contra Cloudflare com mascaramento de segredos (`tools/relatorio_stamps.txt`).
- `tools/gerar_catalogo_familias.py`: script gerador de `assets/stamps_familias/`.

### 4.2 Fluxo de publicação Cloudflare (Direct Upload REST API)
Sem Node.js, Wrangler ou Git. Limites do plano gratuito: **20.000 arquivos** e **25 MB por arquivo**.
Template URL de criação de token: `workers_scripts:edit` (permissão mínima).

1. `GET /user/tokens/verify` e `GET /accounts` — valida o token e descobre `account_id` / `account_name`.
2. `GET`/`PUT /accounts/{id}/workers/subdomain` — garante o subdomínio `*.workers.dev`.
3. `POST /accounts/{id}/workers/scripts/{nome}/assets-upload-session` — envia manifesto incremental (hash por conteúdo + caminho).
4. `POST /accounts/{id}/workers/assets/upload?base64=true` — envia apenas arquivos ausentes no servidor.
5. `PUT /accounts/{id}/workers/scripts/{nome}` — publica o Worker estático atomicamente.
6. `POST /accounts/{id}/workers/scripts/{nome}/subdomain` — ativa URL HTTPS pública (`https://<nome>.<subdominio>.workers.dev`).

Slugs (`normalizar_slug`): 3 a 63 caracteres `[a-z0-9-]`, sem hífen nas pontas, sem acentos.

### 4.3 Armazenamento local (`BASE_DIR/stamps/`) e dimensões WebP
- `album.json`: metadados públicos das figurinhas e configuração de capa (`VERSAO_SCHEMA = 2`).
- `fotos/t/<id>.webp`: miniatura (lado maior ≤ `440 px`, qualidade `78`).
- `fotos/h/<id>.webp`: HD (lado maior ≤ `1920 px`, qualidade `84`).
- `fotos/capa/<id>_t.webp` (lado maior ≤ `960 px`, qualidade `82`) e `fotos/capa/<id>_h.webp` (lado maior ≤ `1920 px`, qualidade `86`): **1 a 3 fotos de capa próprias** (`MAX_FOTOS_CAPA = 3`).

### 4.4 Contrato do `album.json` (schema v2)
- Raiz: `schema` (`2`), `titulo`, `autor`, `atualizado_em` (`YYYY-MM-DD HH:MM`), `capa`, `figurinhas`.
- Cada item em `figurinhas`:
  - `id`, `numero`, `nome_cientifico`, `nome_comum`, `nome_ingles`, `genero`, `familia`, `ordem`, `rank`.
  - `endemismo` (`endemica`, etc.), `ocorrencia_brasil`.
  - `conservacao` (dicionário com siglas/textos MMA, IUCN e CITES, completado com listas embarcadas).
  - `selos`, `especial` (bool), `motivo_especial` (`"Endêmica do Brasil"`, `"Ameaçada (MMA: <sigla>)"`, `"CITES Anexo I"`, `"Ameaçada (IUCN: <sigla>)"`).
  - `favorita` (bool), `local` (ver seção 4.7), `data_foto`, `nota`, `adicionada_em`, `thumb`, `hd`.

### 4.5 Bundle estático e anti-cache (`gerar_arquivos_album`)
Chaves iniciando com `/`:
- `/index.html`, `/styles.css`, `/app.js`, `/manifest.webmanifest`, `/dados/album.json`.
- `/assets/mapa_brasil.json` (bounds + polígonos SVG dos 6 biomas: Amazônia, Cerrado, Caatinga, Mata Atlântica, Pantanal, Pampa).
- `/assets/familias_catalogo.json` (`versao: 1`, `credito`, `ordens` = 45, `familias` = 251; marcação Brasil = 32 ordens e 100 famílias).
- `/assets/familias/<nome>.webp|.svg` (250 `.webp` + `Mohoidae.svg`).
- `/assets/marca/*.svg` (7 SVGs oficiais da marca com `<metadata>` removido).
- `/assets/Figtree-VariableFont_wght.ttf`.
- `/assets/capas/<nome>.webp` (`papagaio.webp`, `gralha.webp`, `tucano.webp`, `saira.webp`, `sabia.webp`).
- `/fotos/capa/*` (quando `foto_origem == "personalizada"`) e `/fotos/t/*`, `/fotos/h/*`.
- **Anti-cache:** `styles.css?v=<sha256[:8]>`, `app.js?v=<sha256[:8]>` e atributo `data-versao="<sha256[:8]>"` no `<html>` para `album.json`.

### 4.6 Interface web (`stamps_web.py`)
- **5 estilos de capa (`CAPAS_ALBUM`):**
  - `mosaico` (alias `m2`, padrão) — ave padrão `tucano.webp`.
  - `caderno` (alias `m1`) — ave padrão `papagaio.webp`.
  - `vitrine` (alias `m3`) — ave padrão `gralha.webp`.
  - `colecionador` (alias `m4`) — ave padrão `papagaio.webp`.
  - `galeria` (alias `m5`) — ave padrão `sabia.webp`.
- **5 visões (`data-visao`):** `capa`, `explorar` (Página 2), `taxonomia`, `familia`, `grade`.
- **Página 2 (`#explorar`):** busca autocompletável WAI-ARIA 1.2, 6 cards em modo Limpo (P1) ou Fotos (P2), drill-downs e mapa vetorial offline dos 6 biomas do Brasil (pinos exatos vs. círculos aproximados).
- **Taxonomia (`#taxonomia` e `#familia`):** ordens e famílias com carimbo/ícone, filtro "Somente Brasil" (32 ordens / 100 famílias vs. 45 ordens / 251 famílias do mundo) e página dedicada por família.
- **Catálogo (`#catalogo`):** breadcrumb, filtros por capítulo, busca na grade, lightbox e slideshow.

### 4.7 Política de privacidade e GPS — Opção 1 (proteção inteligente)
- **Figurinhas públicas** (`ocultar_municipio=False`): mantêm `municipio`, `latitude`/`longitude` exatas (6 casas decimais), `gps_ocultado: false`, `precisao_gps: "exata"` no `album.json` e preservam EXIF/GPS (com `Orientation=1`) e XMP nos WebPs.
- **Figurinhas protegidas** (`ocultar_municipio=True`, sugerido para espécies CR/EN/VU da Portaria MMA 148/2022, CITES Anexo I ou táxons superiores com espécie sensível): `municipio: ""`, `municipio_ocultado: true`, coordenadas ofuscadas deterministicamente (~20 km) em `lat_aprox`/`lon_aprox`, `gps_ocultado: true`, `precisao_gps: "aproximada"` (sem `latitude`/`longitude` exatas), e **remoção total** de EXIF/GPS/XMP dos WebPs.
- **Fotos de capa personalizadas:** sempre geradas **sem** EXIF/GPS/XMP.
- **Ícones de famílias:** verificados no `autoteste.py` para garantir ausência de `GPS`/`Exif`.

### 4.8 Marcação de publicação no arquivo
Após publicar com sucesso, `JanelaPrincipal` grava na foto original `EXIFManager().gravar_publicacao(caminho, "iBirderStamps", foto_id)` → `iBirder|Publicacao|iBirderStamps|<id>`. A tag é preservada em regravações futuras.

---

## 5. Especificação técnica — Índice de fotos processadas (branch `feat/indice-fotos-processadas`)

> **Status:** implementado na branch `feat/indice-fotos-processadas` (`8e81d7e0`, 1 commit à frente de `origin/main`, **pendente de merge**). Não está presente no código-fonte da branch `ibirder-stamps`.

### 5.1 Módulos
- `core/leitor_exif.py`: leitura rápida em passagem única via Pillow (sem ExifTool, sem Qt) de EXIF (`IFD0`, `ExifIFD`, `GPSInfo`, `Interop`, tags Windows `XP*`, `UserComment`), XMP, registro iBirder, status de publicação (`iBirderStamps` / `iNaturalist`) e hash SHA-256.
- `core/indice_fotos.py`: banco SQLite local em `BASE_DIR/indice_fotos.db` (modo WAL, `SCHEMA_VERSAO = "1"`, isolado em `tmp_path` por `tests/conftest.py`). Colunas indexadas + `exif_json` completo, gestão de pastas salvas e exportação CSV.
- `core/varredura_indice.py`: varredura incremental recursiva (`.jpg`, `.jpeg`, `.png`, `.tif`, `.tiff`, `.webp`), ignora pastas ocultas/de sistema (`$recycle.bin`, `system volume information`, `recycler`, `__pycache__`) e links simbólicos/junções, pula arquivos com mesmo tamanho e `mtime`, reconcilia ausentes em 2ª passada e aceita cancelamento via `threading.Event`.
- `ui/dialogs/indice_dialog.py`: janela mestre-detalhe não-modal aberta pelo botão `btn_indice` no cabeçalho ou atalho **Ctrl+I** (tabela ordenável, busca livre incluindo EXIF, prévia, links externos, árvore agrupada/pesquisável de EXIF/XMP, filtros de status Stamps, `VarreduraPastasDialog`, **Verificar arquivos**, **Limpar ausentes**, **Exportar CSV**).

### 5.2 Rastreamento de fotos movidas, copiadas e apagadas
- `EXIFManager._gerar_comandos` gera e preserva no XMP o identificador único estável `iBirder|Arquivo|Id|<uuid4>`.
- `IndiceFotos._localizar_registro_movido` relocaliza por `foto_uid` ou `hash_arquivo` (SHA-256 para fotos antigas) **apenas quando o caminho anterior não existe mais no disco**.
- Cópias onde o arquivo original ainda existe criam novo registro.
- Arquivos apagados ou em mídia desconectada recebem `arquivo_ausente = 1`.

### 5.3 Ponto de convergência com `ibirder-stamps`
- `modules/step6_persistence/registro_ibirder.py` na branch `feat/indice-fotos-processadas` adiciona `extrair_publicacao_stamps`, reconhecendo `iBirder|Publicacao|iBirderStamps|<id>` e variações XMP/EXIF — exatamente a mesma tag gravada por `ibirder-stamps`.

---

## 6. Mapa oficial de branches e pontos de convergência

Base comum: `origin/main` = `fcadcf12` (10/12/2026, Merge PR #33 — rebranding e revisão dos layouts).

### 6.1 Branches não mescladas em `origin/main` (6)
- **`ibirder-stamps`** (local + remota, `4f378da0`, 27/12/2026, +7 commits / 0 atrasados): **iBirder Stamps** completo (`step8_stamps`, Cloudflare, 5 capas, Explorar, mapa de biomas, GPS Opção 1, Taxonomia 45 ordens / 251 famílias, `autoteste.py`, `test_stamps.py`).
- **`feat/indice-fotos-processadas`** (local + remota, `8e81d7e0`, 27/12/2026, +1 commit / 0 atrasados): **Índice SQLite de fotos processadas**, `leitor_exif.py`, `varredura_indice.py`, `indice_dialog.py` (Ctrl+I), `iBirder|Arquivo|Id|<uuid4>`, `extrair_publicacao_stamps`.
- **`origin/claude/project-thread-diiepg`** (remota, `2c2c28b`, 16/12/2026, +3 commits): melhorias na **Fila de fotos** (miniaturas de volta na Trilha, botão **Pular** / **Alt+P** na barra inferior da Trilha, moldura na foto aberta, verificador em 2 passadas e escala da tela com painel escondido; `tests/test_fila_trilha.py`).
- **`origin/claude/project-thread-jqqr52`** (remota, `2afb824`, 16/12/2026, +3 commits): **Varredor de fotos novas em pastas** (`core/varredura_pastas.py`, `ui/dialogs/varredura_dialog.py`, `tests/test_varredura_pastas.py`, **Ctrl+Shift+F** em *Ajuda → Procurar fotos novas em pastas...*).
- **`origin/claude/project-thread-mste4l`** (remota, `9e94759`, 16/12/2026, +1 commit pós-PR #33): **Instalador** — `DisableWelcomePage=no`, `WelcomeLabel1/2` com o slogan e imagens `WizardImageFile`/`WizardSmallImageFile` em **7 escalas DPI** (100% a 250%), com testes em `tests/test_marca.py`.
- **`origin/claude/project-thread-eh6rao`** (remota, `3ef8bd9`, 18/11/2026, +1 commit): versão anterior do aviso de versão instalada no instalador — **superada** por `bdfb5dd` (já mesclado na `main` via `origin/claude/project-thread-q32nt0`). Não mesclar.

### 6.2 Branches já mescladas em `origin/main` (12 remotas históricas)
`origin/claude/dazzling-galileo-f0cka5`, `project-thread-4mwwys`, `4w9ke3`, `5xkwva`, `e8ppua`, `fmjqig`, `mr8s0e`, `q32nt0`, `y74jlc`, `yok10w`, `yowi2a`, `yz8ijh`. Todas já estão incorporadas em `fcadcf12` e podem ser removidas do remoto quando desejado.

### 6.3 Arquivos compartilhados que exigem atenção no merge
- `ui/janela_principal.py`: tocado por `ibirder-stamps`, `feat/indice-fotos-processadas` e `jqqr52`.
- `modules/step6_persistence/registro_ibirder.py`: tocado por `ibirder-stamps` (`SECOES`/`Publicacao`) e `feat/indice-fotos-processadas` (`extrair_publicacao_stamps`).
- `modules/step6_persistence/exif_manager.py`: preservar ambas as tags (`iBirder|Publicacao|*` e `iBirder|Arquivo|Id|*`).
- `tests/test_estilo.py` e `tests/conftest.py`: isolamento de `QSettings`, `memoria_ia.npz` e `indice_fotos.db`.
- `CLAUDE.md`, `CHANGELOG.md`, `guia_do_usuario.md`: conflitos textuais simples (manter ambas as seções).
- `instalador_ibirder.iss` e `tests/test_marca.py`: tocados por `mste4l` (pós-PR #33).

---

## 7. Testes, qualidade e empacotamento

### 7.1 Verificações offline
- Lint: `ruff check .` (regras em `ruff.toml`).
- Testes unitários/integração offline: `python -m pytest tests` (sem rede, sem Chrome; `tests/conftest.py` desvia `QSettings` e `memoria_ia` para diretório temporário).
- Testes específicos do Stamps: `python -m pytest tests/test_stamps.py`.
- Testes de tema/contraste/estilo/marca/diagramação: `test_temas.py`, `test_estilo.py`, `test_marca.py`, `test_diagramacao.py`, `test_revisao_layouts.py`.
- Autoteste completo: `python main.py --smoke-test` (verifica BioCLIP, ExifTool, biomas IBGE, eBird, listas MMA/CITES/BR, manuais, QtMultimedia, iBirder Stamps e mapa QtWebEngine).

### 7.2 Ferramentas de manutenção e validação real (rodar no `ibirder-teste`)
- `python tools/testar_wikiaves.py` (`--visivel`, ou nomes científicos).
- `python tools/testar_stamps.py` (somente leitura por padrão; `--publicar` envia álbum temporário e confirma HTTP 200 e ofuscação/remoção GPS).
- `python tools/gerar_catalogo_familias.py` (regenera `assets/stamps_familias/` a partir de `alchaincyf/huashu-bird-sticker`, `ebird_taxonomy.csv` e `aves_registradas_brasil.csv`).
- `python tools/avaliar_identificacao.py <pasta> [--csv especies.csv]` (relatório inclui seção "Menor táxon possível").
- `python tools/avaliar_memoria.py <pasta>` (simula aprendizado incremental e compara com McNemar).
- `python tools/atualizar_listas_conservacao.py [mma|cites|brasil]` (exige `pdftotext` e internet).

### 7.3 Empacotamento (`ibirder.spec`, `build.ps1`, `instalador_ibirder.iss`)
- `ibirder.spec` é a fonte única do build (local e GitHub Actions). Empacota `assets/`, `Geo/`, `guia_do_usuario.md`, `README.md`, `manual_apis_nuvem.md`, `selenium` e `ai_edge_litert`.
- Descarta `assets/instalador/` (só usado pelo Inno Setup), modelos antigos em `assets/models/` (mantém apenas BioCLIP do manifesto + `bioclip_modelo.json` + `LICENCA_BIOCLIP.txt`), módulos Qt/QML não usados, DevTools e traduções fora de `en-US`/`pt-BR`.
- UPX desligado (evita falso positivo de antivírus).
- Publicação: atualizar `APP_VERSION` em `core/config.py`, mesclar na `main`, criar tag `v<APP_VERSION>` e fazer push.

### 7.4 Restrição do manual embutido
`guia_do_usuario.md` é renderizado pelo parser próprio `ui/dialogs/manual_dialog.py`: suporta `#`, `##`, `###`, `### [ETAPA n] título`, listas `-`/`1.`, `>`, `> **DICA PRO:**`, `---`, links, código inline, **negrito** e *itálico*. **Não suporta tabelas Markdown.**

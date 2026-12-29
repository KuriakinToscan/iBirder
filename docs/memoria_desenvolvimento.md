# Memória Técnica de Desenvolvimento — iBirder

> **Objetivo:** servir como memória técnica portável entre sessões e entre diferentes IAs (Antigravity, Claude Code, Codex, Gemini, ChatGPT etc.), mesmo quando o servidor MCP `ai-memory` não estiver disponível.  
> **Última consolidação:** 29/12/2026 (`origin/main` = `fcadcf12`, `ibirder-stamps` = `4f378da0`, `feat/indice-fotos-processadas` = `8e81d7e0`).

---

## 1. Protocolo de retomada para qualquer IA

Antes de propor alterações ou responder sobre o estado do projeto, leia nesta ordem:
1. [SPEC.md](../SPEC.md) — contratos de dados, arquitetura, módulos, política de GPS, mapa oficial de branches e regras de build.
2. [CLAUDE.md](../CLAUDE.md) — notas operacionais, regras rígidas do projeto e convenções de código/testes.
3. Este arquivo (`docs/memoria_desenvolvimento.md`) — decisões consolidadas, histórico, pendências e pontos de atenção entre branches.
4. Estado real do Git: `git status --short`, `git branch -a`, `git log -n 10 --oneline`.
5. Quando o MCP `ai-memory` estiver disponível no ambiente, consultar também o escopo `workspace="default"`, `project="ibirder_testes"` (páginas fixadas em `concepts/`, `decisions/` e `gotchas/`).

---

## 2. Linha do tempo consolidada

- **v1.2:** busca interna no WikiAves (`getTaxonsJSON.php`), etapas 2–5 paralelas, player QtMultimedia (AAC/M4A), correção de Darwin Core/GPS/endemismo, eBird embarcado, mapa incremental, logs com mascaramento, CI/build automático.
- **v1.3:** listas de conservação embarcadas (Portaria MMA 148/2022 + CITES + ocorrência no Brasil), aviso de foto já processada, renomeação segura (`NomeComum_aaaammdd`) com histórico `renomeacoes.csv` e desfazer, instalador enxuto.
- **v1.4:** publicação no iNaturalist via OAuth 2.0 + PKCE (issue #9, fase 1), temas iniciais (Off-White, Clean, Clássico), base de layouts, fila de fotos, busca rápida Ctrl+K, pré-processamento reduzido, verificação diária de versão no GitHub, `config.json` atômico, instância única (`QLocalServer`), `ruff` no CI.
- **v1.5:** troca do MobileNetV2 pelo **BioCLIP LiteRT INT8** (`modelo-bioclip-1`, 46,7% vs 16,3% no top-1 geral em 300 fotos do Brasil), prior Brasil (`ia_sem_gps_brasil`), nuvem obrigatória quando configurada, volta ao redimensionamento esticado `224x224` (46,0% vs 41,5% letterbox), ferramentas `avaliar_identificacao.py` e `amostra_inaturalist.py`.
- **v1.6 (até `origin/main` `fcadcf12`, 10/12/2026 — PR #33):**
  - Modo claro/escuro + 6 paletas (`core/temas.py`).
  - Layouts novos: **Trilha** (padrão de instalação nova), **Cartões de escolha**, **Mesa de luz** e **Foco**; remoção do **Quadro da sessão** (`quadro → mesa_luz`).
  - Instalador em PT-BR com aviso de versão já instalada (`bdfb5dd`).
  - Identificação ao menor táxon possível (`modules/step1_identity/hierarquia.py`, 28/11/2026).
  - Memória da IA com aprendizado sem treino (`core/memoria_ia.py`, 28/11/2026).
  - Busca por nome popular em português (`aves_registradas_brasil.csv`, 28/11/2026).
  - Revisão de estilos (08/12/2026): foco visível 2 px, texto mínimo 12 px, certeza dita pela origem (`core/rotulo_certeza.py`).
  - Rebranding 12/2026 (`docs/marca.md`, `assets/marca/`, PR #33).
- **Frentes paralelas pós-PR #33 (16/12/2026 a 27/12/2026, ainda fora da `main`):**
  - `origin/claude/project-thread-mste4l` (`9e94759`, 16/12/2026): tela de Boas-vindas do instalador e imagens em 7 escalas DPI.
  - `origin/claude/project-thread-diiepg` (`2c2c28b`, 16/12/2026): miniaturas de volta na Trilha, botão Pular/Alt+P na barra inferior, carregamento leve para pastas grandes.
  - `origin/claude/project-thread-jqqr52` (`2afb824`, 16/12/2026): varredor de fotos novas em subpastas (`core/varredura_pastas.py`, Ctrl+Shift+F).
  - `ibirder-stamps` (`435f99e`..`4f378da`, 26–27/12/2026, 7 commits): módulo completo **iBirder Stamps** (Cloudflare Workers Static Assets, 5 capas, Página 2 Explorar, mapa de biomas, GPS Opção 1, Taxonomia com 45 ordens / 251 famílias).
  - `feat/indice-fotos-processadas` (`8e81d7e0`, 27/12/2026, 1 commit): índice SQLite local (`indice_fotos.db`), `leitor_exif.py`, varredura incremental, `indice_dialog.py` (Ctrl+I), rastreamento de movidas via `iBirder|Arquivo|Id|<uuid4>` + SHA-256, detecção do iBirder Stamps.
  - **Tela inicial / Hub (29/12/2026 — mockup aprovado):** especificação e mockup HTML oficial **A2 — Coluna Lateral Editorial** (`docs/mockups/SPEC_TELA_INICIAL.md`, `docs/mockups/mockup_a2_lateral.html`, prévias em `docs/mockups/previews/a2_lateral*.png`), aprovado após painel comparativo unânime **10×0** (5 especialistas + 5 leigos, média geral `9,25`).
  - **Módulo de identificação repaginado (29/12/2026 — 3 mockups aprovados):** `docs/mockups/SPEC_MODULO_IDENTIFICACAO.md` (`status: aprovado`), `mockup_id_m1_estudio.html` (**M1 Estúdio — padrão**, `8,40`), `mockup_id_m2_trilha.html` (**M2 Trilha Fluida**, `7,45`) e `mockup_id_m3_mesaluz.html` (**M3 Mesa de Luz**, `7,81`, líder entre especialistas com `8,38`), substituindo os 6 layouts legados com paletas calibradas *ardósia-mata* (escuro padrão) e *off-white mineral* (claro), botão iNaturalist suprimido temporariamente e rótulo **`Publicar iBirder Stamps`**.

---

## 3. Decisões arquiteturais consolidadas

1. **IA local BioCLIP em LiteRT INT8 (`modelo-bioclip-1`):** pesos fora do Git (Release dedicada conferida por SHA-256). Nunca sobrescrever uma Release de modelo — modelo novo exige novo `MODELO_RELEASE`.
2. **Nuvem sempre consultada quando configurada:** a confiança local não discrimina acerto de erro suficientemente na amostra do Brasil; sem nuvem, exibe sugestão a conferir (ou inconclusiva abaixo de `0.30`).
3. **Não automatizar envio ao WikiAves:** o item 13.3 dos Termos de Uso (v02, 31/08/2021) proíbe bots e operações massificadas. Não fazer identificação em lote nem enviar fotos automaticamente ao WikiAves.
4. **iBirder Stamps via Cloudflare Workers Static Assets Direct Upload REST API:** elimina necessidade de Node.js, Wrangler ou Git para o usuário final; usa token com permissão mínima (`workers_scripts:edit`).
5. **Política de GPS no iBirder Stamps (Opção 1 — proteção inteligente):**
   - Fotos públicas: mantêm município, `latitude`/`longitude` exatas no `album.json` e EXIF/GPS (`Orientation=1`) + XMP nos WebPs.
   - Fotos protegidas (ameaçadas MMA 148/2022, CITES Anexo I ou táxon superior com espécie sensível): ocultam município, ofuscam coordenadas deterministicamente (~20 km em `lat_aprox`/`lon_aprox`) e removem todo EXIF/GPS/XMP dos WebPs.
   - Capas próprias: sempre sem EXIF/GPS/XMP.
6. **Catálogo taxonômico e mapa do Stamps 100% offline:** mapa vetorial dos 6 biomas gerado de `Geo/biomas.geojson` sem `shapely` em runtime; catálogo de 45 ordens / 251 famílias (32 ordens / 100 famílias no Brasil) com ícones 200 px sem EXIF/GPS (`huashu-bird-sticker`, CC BY 4.0) e `Mohoidae.svg` (CC0/GPL v3).
7. **Rastreamento estável no Índice (`feat/indice-fotos-processadas`):** SQLite WAL + UUID v4 persistido em `iBirder|Arquivo|Id|<uuid4>` (fallback SHA-256 para fotos antigas). Relocalização ocorre apenas se o caminho anterior deixou de existir; cópias criam novo registro.
8. **Convergência Stamps ↔ Índice:** tag XMP única `iBirder|Publicacao|iBirderStamps|<id>`, gravada pelo `ibirder-stamps`, preservada por `EXIFManager._gerar_comandos` e lida por `extrair_publicacao_stamps` na branch `feat/indice-fotos-processadas`.
9. **Mapa OSM no modo escuro:** não inverter cores dos tiles (preferência do mantenedor em 18/11/2026); escurecer apenas controles e legenda. Pinos de vocalização visíveis por padrão.
10. **Nova Tela Inicial (A2 — Coluna Lateral Editorial, aprovada em 29/12/2026):** estilo *Vitrine fotográfica* (`m3`) com `assets/stamps_capas/gralha.webp` 100% visível à direita, título em destaque à esquerda, 4 cards compactos só com título em repouso (*Identificar espécie*, *Indexar imagens*, *Publicar imagens*, *Ajuda*) + linha fixa de descrição no hover/foco (vazia em repouso, `0 px` de *layout shift*), rodapé centralizado (`[GitHub] Repositório · GNU GPL v3 · Kuriakin Humberto Toscan · 2026`) e pílula da espécie no canto inferior direito. Contrato completo em `docs/mockups/SPEC_TELA_INICIAL.md`.
11. **Módulo de Identificação unificado (M1/M2/M3, aprovado em 29/12/2026):** os 6 layouts legados serão substituídos por **M1 — Estúdio Fotográfico (padrão)**, **M2 — Trilha Fluida** e **M3 — Mesa de Luz Unificada**, alternáveis nas *Configurações*. Paletas recalibradas com contraste WCAG 2.2 AA: **Escuro suavizado (*ardósia-mata*)** `#161F1E`/`#1E2A28`/`#263633` (padrão) e **Claro suavizado (*off-white mineral*)** `#E6EAE8`/`#F2F5F3`/`#E1E7E4`. Botão iNaturalist suprimido temporariamente; rótulo **`Publicar iBirder Stamps`**. Contrato completo em `docs/mockups/SPEC_MODULO_IDENTIFICACAO.md`.

---

## 4. Estado das branches e ordem recomendada de integração

Todas as branches não mescladas partem diretamente de `origin/main` (`fcadcf12`, 0 commits atrás):

1. **`origin/claude/project-thread-mste4l` (`9e94759`):** menor superfície de conflito (`instalador_ibirder.iss`, `assets/instalador/`, `tests/test_marca.py`, `CHANGELOG.md`).
2. **`origin/claude/project-thread-diiepg` (`2c2c28b`):** foco em `ui/layouts/trilha.py`, `ui/widgets/painel_fila.py`, `tests/test_fila_trilha.py`.
3. **`origin/claude/project-thread-jqqr52` (`2afb824`):** adiciona `varredura_pastas.py` e `varredura_dialog.py` (conflito leve em `ui/janela_principal.py` e docs). Avaliar sobreposição funcional com a varredura de `feat/indice-fotos-processadas`.
4. **`ibirder-stamps` (`4f378da0`):** frente grande e isolada em `modules/step8_stamps/` + `assets/stamps_*` + UI Stamps + docs.
5. **`feat/indice-fotos-processadas` (`8e81d7e0`):** exige mescla cuidadosa em `modules/step6_persistence/exif_manager.py`, `modules/step6_persistence/registro_ibirder.py`, `ui/janela_principal.py`, `tests/conftest.py` e `tests/test_estilo.py` (além de alinhar docs).
6. **`origin/claude/project-thread-eh6rao` (`3ef8bd9`):** **descartar / não mesclar** — superada por `bdfb5dd` (`q32nt0`), já na `main`.

> **Branches já mescladas em `origin/main` (12 remotas):** `dazzling-galileo-f0cka5`, `project-thread-4mwwys`, `4w9ke3`, `5xkwva`, `e8ppua`, `fmjqig`, `mr8s0e`, `q32nt0`, `y74jlc`, `yok10w`, `yowi2a`, `yz8ijh`.

---

## 5. Pendências técnicas conhecidas

- **Publicação iNaturalist (issue #9 / #13):** registrar o app iBirder em `inaturalist.org/oauth/applications` com redirect URI exato `http://127.0.0.1:8913/callback` e preencher `INAT_APP_ID` em `core/inat_oauth.py`. Testar no `ibirder-teste` se a API aceita `license` no corpo de `POST /observations` e o comportamento de expiração do token OAuth.
- **Calibração da identificação ao menor táxon (`hierarquia.py`):** recalibrar `LIMIARES_PADRAO`, `TEMPERATURA_PADRAO`, `LIMIAR_INAT_ESPECIE` e `LIMIAR_INAT_ANCESTRAL` com a seção "Menor táxon possível" de `tools/avaliar_identificacao.py` no `ibirder-teste`.
- **Calibração da memória da IA (`memoria_ia.py`):** validar `alfa=5` e `beta=20` com fotos reais usando `tools/avaliar_memoria.py` (cossenos imagem × imagem do BioCLIP são altos, 0,6–0,9).
- **WikiAves fase 2 (assistente manual):** preparar foto/espécie/data/município e checklist das regras e abrir página de envio (nunca automatizar envio nem armazenar senha). Confirmar se o WikiAves aceita envio apenas em nível de gênero.
- **Integração de branches:** decidir ordem de PR/merge para `ibirder-stamps`, `feat/indice-fotos-processadas`, `diiepg`, `jqqr52` e `mste4l` (e avaliar eventual limpeza das 12 branches já mescladas e da `eh6rao`).
- **Teste real Cloudflare do Stamps:** rodar `python tools/testar_stamps.py --publicar` no `ibirder-teste` quando houver alterações no `cloudflare_client.py` ou no `stamps_web.py`.
- **Ambiente `ibirder-teste`:** manter até o usuário pedir remoção (`conda env remove -n ibirder-teste`).
- **Implementação PySide6 da nova interface (Tela Inicial A2 + M1/M2/M3) e novo instalador:** traduzir `mockup_a2_lateral.html` e `mockup_id_m{1,2,3}_*.html` para `ui/` + `core/temas.py` (paletas *ardósia-mata* e *off-white mineral*), suprimir botão iNaturalist temporariamente, renomear `Publicar iBirder Stamps`, validar com `ruff`, `pytest` e `--smoke-test`, e gerar nova versão do instalador (`build.ps1` / Inno Setup / Release).

---

## 6. Armadilhas críticas (não quebrar)

1. `XMP-dwc:ScientificName` **não existe** no ExifTool e falha em silêncio — usar sempre `XMP-dwc:TaxonScientificName`, `TaxonFamily`, `TaxonRank`, `IdentificationQualifier`.
2. `guia_do_usuario.md` é exibido por `ui/dialogs/manual_dialog.py`, que **não suporta tabelas Markdown**.
3. `tests/test_temas.py` falha se houver cor `#RRGGBB` fixa em `ui/` (exceto cores de dados do mapa) ou contraste abaixo de 4,5:1 (7:1 em Alto contraste).
4. `POST /observation_photos` do iNaturalist exige **id numérico** (UUID retorna HTTP 422). `place_id` do Brasil é **6878** (6857 é Reino Unido).
5. `tests/conftest.py` redireciona `QSettings` e `memoria_ia` (e `indice_fotos.db` na branch `feat/indice-fotos-processadas`) para pastas temporárias; novos recursos persistentes devem seguir o mesmo padrão.
6. Em `ui/layouts/`, nunca conectar sinais persistentes (estado/fila) a lambdas — sempre usar métodos para evitar `Internal C++ object already deleted` na troca de layout.
7. Nunca adicionar tamanho fixo a painéis compartilhados (como `referencia`); limitar o contêiner externo.
8. Nunca reintroduzir `setFixedHeight` calculado no `setText` para Descrição/Etimologia; usar `TextoAutoAltura`.
9. No campo de busca (`busca_especies.py`), não ligar `returnPressed` diretamente à busca (Enter precisa respeitar `resolver_digitado` e sugestões).
10. Nunca versionar `config.json` nem expor chaves/tokens em logs ou relatórios.

---

## 7. Comandos úteis (Windows / PowerShell)

```powershell
# Status e mapa de branches
git status --short
git branch -a
git for-each-ref --no-merged=origin/main --format="%(refname:short) | %(objectname:short) | %(committerdate:short) | %(subject)" refs/heads refs/remotes/origin

# Lint e testes offline
ruff check .
python -m pytest tests
python -m pytest tests/test_stamps.py tests/test_estilo.py

# Autoteste completo (no ambiente com PySide6/BioCLIP)
python main.py --smoke-test

# Testes reais (rodar no ambiente conda ibirder-teste)
python tools\testar_wikiaves.py
python tools\testar_stamps.py
python tools\gerar_catalogo_familias.py
```

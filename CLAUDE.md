# iBirder — notas para o Claude Code

Aplicativo desktop (Windows) em Python 3.12 + PySide6 para identificação de aves por foto.
Pipeline em `core/orchestrator.py`; etapas em `modules/step1..step6`, publicação no iNaturalist em `modules/step7_publicacao` e álbum online iBirder Stamps em `modules/step8_stamps` (branch `ibirder-stamps`); interface em `ui/`.
Especificação técnica consolidada em `SPEC.md` e memória portável de desenvolvimento (agnóstica de IA) em `docs/memoria_desenvolvimento.md`.

## Ambiente de testes do usuário (Windows / Anaconda)

O usuário mantém um ambiente conda **`ibirder-teste`** no computador dele, criado para testes reais
que não podem rodar no servidor do Claude (o Cloudflare do WikiAves bloqueia IPs de datacenter,
inclusive com Chrome headless).

- Criado com `conda create -n ibirder-teste python=3.12`; já tem o `requirements.txt` completo
  instalado, então roda o app inteiro (`python main.py`) a partir do ZIP da branch.
- Teste real do WikiAves: `python tools\testar_wikiaves.py` (opções: `--visivel`, ou nomes
  científicos como argumentos). O relatório sai em `tools\relatorio_wikiaves.txt`.
- Quando precisar validar algo que dependa de sites externos bloqueados aqui, peça ao usuário
  para rodar no `ibirder-teste`. Se forem necessárias outras bibliotecas, diga exatamente qual
  `pip install` executar nesse ambiente.
- **Pendente:** quando o ambiente não for mais necessário, lembrar o usuário de removê-lo com
  `conda env remove -n ibirder-teste`. Não remover sem o usuário pedir.

## WikiAves (validado em 16/10/2026 no Windows do usuário, 10/10 casos corretos)

- O site fica atrás do Cloudflare: requisições HTTP simples recebem 403. Usar o Chrome via
  Selenium (`modules/step2_biology/wiki_scraper.py`).
- Fluxo: busca interna `getTaxonsJSON.php?term=<nome científico>` (campos `wid`, `label`, `nome`)
  → `/wiki/<wid>` → extração. Lista vazia `[]` = espécie não existe no WikiAves (resposta
  definitiva, não usar buscadores externos: antes isso trocava *Haemorhous cassinii* pelo guaxe).
  DuckDuckGo/Bing só quando a busca interna falha (erro/Cloudflare).
- Só aceitar resultado com o mesmo nome científico (exato ou gênero + espécie) e exigir o nome
  científico na página extraída.

## Dados e fontes (verificados em 16/10/2026)

- Modelo local (v1.5): BioCLIP (imageomics/bioclip, MIT) em LiteRT INT8 dinâmico, zero-shot
  (`modules/step1_identity/bioclip.py`): embedding da foto x textos de 11.168 espécies (catálogo eBird +
  Brasil; 1.759 marcadas do Brasil). Arquivos na Release de pré-lançamento `modelo-bioclip-1`, descritos
  (bytes + SHA-256) em `assets/models/bioclip_modelo.json`; `python -m core.model_manager` baixa e confere
  (build do instalador; pelo ZIP, a 1ª identificação baixa). Release de modelo nunca é sobrescrita:
  modelo novo = `MODELO_RELEASE` novo no workflow "Converter BioCLIP" + manifesto novo.
  Núcleos: `threads_padrao()` (metade dos lógicos, 1 a 4; 4 núcleos aqui: 59 ms com 1, 21 ms com 4).
- MobileNetV2 "Birds V1" (até a v1.4; 965 espécies, ~230 no Brasil): só referência da avaliação,
  fora do instalador (`ibirder.spec`).
- iNaturalist: lugar Brasil = `place_id` 6878 (6857 é o Reino Unido). Endemismo vem de
  `establishment_means` no detalhe do táxon com `preferred_place_id=6878`.
- O iNaturalist não tem a lista nacional (ICMBio) nem os anexos da CITES: desde a v1.3 elas vêm
  das tabelas embarcadas (seção abaixo). Do iNaturalist vêm só as listas estaduais e de outros
  países ("Outras avaliações"). Sem dado, mostrar "Não disponível", nunca inventar "Não Avaliado".
- Gravações do iNaturalist são ~47% `.m4a` (AAC): o QtWebEngine do PySide6 (pip) não toca AAC;
  usar o player QtMultimedia (`ui/widgets/audio_player.py`).

## Listas de conservação embarcadas (v1.3)

- `assets/conservacao/`: `lista_nacional_aves_mma2022.csv` (Portaria MMA 148/2022, com `inat_id`),
  `cites_aves.csv` (Species+, com sinônimos) e `aves_registradas_brasil.csv` (iNaturalist, place 6878).
- Geradas por `python tools/atualizar_listas_conservacao.py [mma|cites|brasil]` (exige `pdftotext`);
  consultadas por `modules/step3_geography/listas_conservacao.py`.
- Subespécie da portaria só casa com subespécie no iNaturalist (nunca marcar a espécie inteira).

## Postagem no iNaturalist e no WikiAves (issue #9; decisões de 24/10/2026)

- **iNaturalist (fase 1, implementada)**: `core/inat_oauth.py` (OAuth 2.0 com **PKCE**, sem client
  secret; retorno em `http://127.0.0.1:8913/callback`; access token salvo em `inat_oauth_token` e trocado
  por JWT em `/users/api_token`), `modules/step7_publicacao/` (corpo da observação, envio e thread) e
  `ui/dialogs/publicar_inat_dialog.py` (conferência obrigatória). API v1: `POST /observations` e depois
  `POST /observation_photos` com o **id numérico** (UUID dá 422). O JWT de 24 h em `inat_api_token`
  continua só para a identificação.
- **Pendente:** registrar o aplicativo iBirder em inaturalist.org/oauth/applications com o redirect URI
  acima, exatamente igual, e preencher `INAT_APP_ID` em `core/inat_oauth.py`. Até lá o botão explica que
  a publicação não está ativa (o `config.json` aceita `inat_app_id` para testes).
- **Não verificado sem teste real** (rodar no `ibirder-teste`): se a API aceita `license` no corpo da
  observação (o app registra no log quando a licença aplicada difere da pedida) e se o access token OAuth
  expira (o fluxo refaz o login uma vez se `/users/api_token` responder 401).
- Licenças padrão: **observação CC BY**; a da **foto** segue a conta do usuário (recomendado CC BY-NC).
  Só observações em CC0, CC BY ou CC BY-NC vão para o GBIF. Geoprivacidade **aberta** por padrão, com
  sugestão de **ocultada** para espécies CR/EN/VU da Portaria MMA 148/2022 ou do Anexo I da CITES.
- O id da observação é gravado como `iBirder|Publicacao|iNaturalist|<id>`. Regravar a foto **não** remove
  essa tag (`EXIFManager._gerar_comandos`).
- **WikiAves** (Termos de Uso v02, 31/08/2021): o item 13.3 proíbe mineração de dados, bots e
  "operações massificadas". **Não automatizar o envio.** A fase 2 (ainda não feita) é um assistente: o
  app prepara foto, espécie, data e município, mostra o checklist das regras (mídia própria; ave nativa
  pela lista do CBRO e em liberdade; sem pessoa, borda ou assinatura) e abre a página de envio, e o usuário
  envia manualmente, logado na própria conta. Nunca guardar a senha do WikiAves.
- A leitura automatizada da etapa 2 foi mantida por decisão do mantenedor (uso não comercial, com
  crédito; issue #10 fechada). Os textos wiki estão em CC BY-NC-SA 4.0 (item 12.6 dos termos).
- O ambiente do Claude não alcança wikiaves.com.br: para ler páginas do site, pedir o texto ao usuário.

## Temas (v1.4; paleta x modo desde a v1.6)

- Tokens em `core/temas.py`: `PALETAS` (offwhite, clean, classico, gralha, sabia, contraste) x modo
  (claro, escuro). Paleta salva em `config.json` `"tema"` (nome mantido por compatibilidade) e preferência
  em `"modo"` (`sistema`, `claro`, `escuro`). `StyleManager.apply_theme(app, tema=, modo=)`; com `sistema`,
  ouve `styleHints().colorSchemeChanged`. Paleta nova: só cores-base por modo (`TOKENS_BASE`), o resto
  sai de `derivar_tokens`; os testes exigem 4,5:1 nas 12 combinações (7:1 no Alto contraste).
- Ícones SVG de `assets/` com traço `#374151`: usar `StyleManager.definir_icone(botao, caminho)`, que
  recolore pelo tema e refaz na troca. Mapa: `definirModoEscuro()` no JS escurece só controles e legenda; o OSM NÃO é invertido
  (o mantenedor achou estranho, 18/11/2026). Pinos dos cantos (`camadaAudios`) visíveis por padrão.
- Nada de cor fixa na `ui/`: escrever QSS/HTML com `var(--token)` e aplicar por
  `StyleManager.estilizar(widget, qss)` / `StyleManager.definir_texto(rotulo, html)`, que guardam o
  modelo e renderizam de novo na troca de tema (sem reiniciar). `tests/test_temas.py` acusa `#RRGGBB`
  na `ui/` (exceto as cores de dado do mapa) e contraste de texto abaixo de 4,5:1.
- Marca (rebranding de 12/2026): logo, ícone e pino em `assets/marca/` (SVG vetor puro do kit; `core/marca.py`).
  O logo segue o MODO, não a paleta (uma cor no Alto contraste); cabeçalho em `ui/widgets/cabecalho.py` (56 px,
  logo com no mínimo 160 px de largura, slogan só com largura >= 1200 px). Imagens do assistente do instalador em
  `assets/instalador/` (fora do app pelo `ibirder.spec`). `tests/test_marca.py`.
- Layouts (`ui/layouts/`): a janela cria os painéis uma vez (`Paineis`) e toda a lógica fala com
  eles; um layout só os posiciona em `montar()` (cada painel uma vez). Trocar de layout reparenta os
  painéis (`JanelaPrincipal._aplicar_layout`), sem recriar. Escolha em `config.json` (`"layout"`); ids que saíram na v1.6 (`guiado`, `mesa`) viram
  `trilha`/`mesa_luz` por `LAYOUTS_RENOMEADOS` (`core/config.py`), na leitura do config e em `obter_layout`.
  A etapa atual (sem foto, identificando, conferir, gravada...) fica em `ui/estado_identificacao.py`.
  Painéis de `PAINEIS_EXTRAS` (hoje só a `fila`) entram só nos layouts que os declaram em
  `paineis_extras`; nos outros, a janela os guarda escondidos (filhos da janela).
- Trilha (`ui/layouts/trilha.py`, padrão de instalação nova; config sem `"layout"` = `completo`): páginas num
  `QStackedWidget`, limite de avanço por `MAXIMO_POR_ETAPA`; o card da foto muda de página (`PortaFoto` nas
  etapas 1 e 2, fora de layout porque é quadrado). `JanelaPrincipal._mostrar_widget` troca a página do
  `QStackedWidget` que contém o widget (Ctrl+K, Ctrl+S, Ctrl+Shift+O).
- Cartões de escolha (`ui/layouts/cartoes.py`, `ui/widgets/cartao_candidata.py`): `EstadoIdentificacao.candidatas`
  (top3 sem repetir, a espécie da IA primeiro) e `confirmar()`/`especie_confirmada`; `PainelCartoes` é painel extra
  (`cartoes`), "horizontal" nos Cartões e "vertical" na Trilha. Foto de referência: `core/fotos_referencia.py`
  (`default_photo` do iNaturalist, cache em `temp/candidatas/`). "É esta" na espécie aberta só confirma (sem
  WikiAves); em outra, busca manual. `limpar(manter_foto=True)` preserva as candidatas.
- Mesa de luz (`ui/layouts/mesa_luz.py`): fila na vista "tira" (sem fotos, só a barra: `PainelFila.ajustar_tira_vazia`),
  cartões "vertical" numa `SecaoRecolhivel` (acordeão `GrupoSecoes`); sua foto e a referência em `ParFotos`
  (dois cards quadrados do MESMO tamanho lado a lado, Fonte e Lens embaixo da referência; pedido de 28/11/2026; nada por cima da foto). Setas ← → por `QShortcut` (contexto WidgetWithChildren; o
  `QLineEdit` fica com as setas pelo ShortcutOverride) chamam `PainelFila.abrir_vizinha`. Não pôr tamanho fixo em
  painel compartilhado (ex.: `referencia`): limitar o contêiner, senão o limite vaza para os outros layouts.
- Quadro da sessão: REMOVIDO depois da v1.6 (pedido do mantenedor, 27/11/2026); `"quadro"` migra para `mesa_luz` por
  `LAYOUTS_RENOMEADOS`. Não há mais vista "colunas" nem lista de pastas recentes. Fila: vistas "lista" (Foco), "tira"
  (Mesa de luz; barra acima das miniaturas; lado pela altura da janela, `lado_tira_para`, 88 a 136 px) e "grade" (Trilha); nas duas últimas, `DelegadoCartaoFila` desenha cartões
  de tamanho fixo (miniatura quadrada com a foto inteira, selo da situação, nome do arquivo + espécie/situação).
  Ativar a foto já aberta emite `PainelFila.atual_ativada` e não reabre. Verificador em duas passadas (registros, depois miniaturas
  priorizadas pelas visíveis, `indices_visiveis`/`priorizar`), miniatura RGB no lado `lado_miniatura(escala)`. A tira
  vazia esconde a lista: `definir_vista` sempre a mostra de novo. Na Trilha o Pular é da barra inferior (Alt+P;
  `mostrar_pular(False)` no painel, `fila_alterada` atualiza o botão). `tests/conftest.py` desvia o QSettings do painel
  para um .ini temporário.
- Foco (`ui/layouts/foco.py`, revisto em 28/11/2026): `PalcoFoto` (QGraphicsView) espelha o card da foto pelo sinal
  `ImageCardWidget.imagem_alterada`; o card fica guardado num widget escondido (não aparece duas vezes). Nada flutua sobre
  a foto: coluna da direita = identificação (`_RolagemNatural`) + `QStackedWidget` (candidatas | ficha em abas); com a
  ficha aberta a coluna vai a 36% da largura (520 a 760 px). Fila à esquerda; abaixo de 1500 px começa recolhida no botão
  "Fila" (F alterna). Só a lista de atalhos (`Sobreposicao`, pedida pela pessoa) fica sobre o palco.
  Animações: `definir_animacoes`/`animacoes_ativas` (config `"animacoes"`).
- Controles de layout (`_Controle*`, QObject filho da raiz): ligar sinais do estado/fila (que sobrevivem ao layout) a
  MÉTODOS, nunca a lambdas; `JanelaPrincipal._desligar_controles` apaga os controles antes de montar o layout novo.
- Procurar fotos novas (29/11/2026; Ajuda → "Procurar fotos novas em pastas...", Ctrl+Shift+F): `core/varredura_pastas.py`
  (sem Qt; critério = `ler_registro` não None, o mesmo da fila) e `ui/dialogs/varredura_dialog.py` (QThread; "Abrir na fila"
  chama `PainelFila.carregar_pasta` só nos layouts com fila). Não segue links/junções e pula pastas ocultas/de sistema.
- Mesa de trabalho: `core/fila_fotos.py` (fila sem Qt) e `ui/widgets/painel_fila.py`, que segue o
  `EstadoIdentificacao` (foto aberta, gravada) e pede à janela para abrir a próxima. Não identificar
  em lote: o WikiAves proíbe operações massificadas (termos, item 13.3).
- Busca de espécies (Ctrl+K): `core/catalogo_especies.py` (eBird embarcado + registradas no Brasil, com
  `nome_popular`/`nomes_alternativos` pt-BR do iNaturalist no `aves_registradas_brasil.csv`) e
  `ui/widgets/busca_especies.py`, que também trata o Enter do campo (o Qt entrega o Enter ao campo antes
  de ativar a sugestão: não ligar `returnPressed` à busca). Enter e lupa passam por `buscar_texto` →
  `resolver_digitado`: nome popular ambíguo/parcial abre a lista, não busca. `resolver_nome` (nuvem) não
  aceita português. O nome pt embarcado só busca; a ficha usa o do WikiAves.

- Diagramação (revisão de 27/11/2026): Descrição/Etimologia são `TextoAutoAltura` (altura pela largura atual; não
  voltar a `setFixedHeight` calculado no setText). Fotos fora de layout: `PortaFoto`, `ParFotos`, `ColunaFotos` (várias empilhadas que
  cabem na altura) e `FotosLadoALado` (empilha em janela estreita). `tests/test_diagramacao.py` confere sobreposição e
  bordas em 1920, 1366 e 1000 px. Capturas da janela real offscreen: ferramenta em
  `/mnt/project-files/diagramacao-revisao/ferramentas/` (fora do repositório).

## Robustez (v1.4)

- Respostas da nuvem: `interpretar_resposta_inat` / `interpretar_resposta_google` (`id_worker.py`) só aceitam
  nomes que `core/catalogo_especies.resolver_nome` reconhece (eBird embarcado; o iNat também aceita
  `iconic_taxon_name == "Aves"`). Testes em `tests/test_cascata_nuvem.py`.
- Pré-processamento sem recorte (`modules/step1_identity/preprocessamento.py`): JPEG aberto com `draft`
  (lado maior >= 896 px), depois **esticado** para 224x224 (sem borda: em 14/11/2026, 200 fotos de espécies
  conhecidas, esticar 46,0% x letterbox 41,5% no top-1); nuvem com 1024 px, JPEG 85. Prior Brasil
  (`ranking_por_especie`, `usar_prior_brasil` em `id_worker.py`; config `ia_sem_gps_brasil`, padrão true)
  e nuvem SEMPRE consultada quando configurada: a confiança local não discrimina acerto (amostra geral de
  14/11/2026: 29% das fotos de espécies conhecidas). Sem nuvem: sugestão a conferir, ou inconclusiva
  abaixo de `LIMIAR_SUGESTAO` (0,30). Calibrar limiar só com um modelo novo.
- `config.json`: gravação atômica; JSON ilegível vira `config.json.corrompido` e a janela avisa.
- Instância única por `QLocalServer` (`core/instancia_unica.py`), desligada no `--smoke-test`.
- Interpretador LiteRT só com `_interpreter_lock` (`carregar_classificador` em `id_worker.py`). Não há OTA
  de modelo além do download conferido do manifesto. Testes do worker usam um classificador falso;
  `tests/test_modelo_bioclip.py` roda o modelo real quando ele está baixado (o CI baixa antes dos testes).
- CI roda `ruff check .` (regras em `ruff.toml`); rode antes de enviar.
- Avaliação da IA: `python tools/avaliar_identificacao.py <pasta> [--csv especies.csv]` no `ibirder-teste`
  (relatório em `tools/relatorio_avaliacao.txt`).
  BioCLIP em LiteRT: `tools/converter_bioclip_litert.py` só roda em Linux (litert-torch) e o Hugging Face é
  bloqueado no servidor do Claude: converter pelo workflow "Converter BioCLIP" (artifact `bioclip-litert`) e avaliar
  no Windows com `--bioclip-litert <pasta>` (a pasta do app, `assets\models\bioclip`, serve: dá os modos
  `litert-int8d` e `litert-mundo`). Amostra de fora do Brasil: `tools/amostra_inaturalist.py --lugar <nome|place_id>`. Medido em 14/11/2026 (PyTorch, INT8 simulado): amostra geral 47,3% x 16,3%
  do app; espécies conhecidas 60,5% x 59,0%. O MobileNetV2 atual NÃO conhece *Furnarius rufus* nem
  *Turdus rufiventris*: separe as métricas "só espécies conhecidas".

## Identificação ao menor táxon (28/11/2026)

- `modules/step1_identity/hierarquia.py`: soma das probabilidades das espécies por gênero/família/ordem (eBird
  embarcado), temperatura p^(1/T) e `decidir()` em cascata. Rank pelo nome (`rank_por_nome`: binômio, `-idae`,
  `-iformes`, senão gênero); o resultado da etapa 1 traz `rank` e `rotulo_taxon` ("Sporophila sp.").
- **Limiares PROVISÓRIOS** (`LIMIARES_PADRAO`, `TEMPERATURA_PADRAO`, `LIMIAR_INAT_ESPECIE`/`ANCESTRAL` no id_worker),
  configuráveis no `config.json`. Recalibrar com a seção "Menor táxon possível" do `tools/avaliar_identificacao.py`
  rodado no `ibirder-teste` (PR #27).
- Acima de espécie o orquestrador não chama WikiAves, IUCN, conservação nem sons (`_iniciar_etapas_taxon_superior`);
  nunca herdar categoria de espécie para o gênero. EXIF: `XMP-dwc:TaxonRank` e `XMP-dwc:IdentificationQualifier`
  (conferidos no ExifTool embarcado). WikiAves aceitar envio só com gênero: não verificado.

## Memória da IA (aprendizado com o uso, 28/11/2026)

- `core/memoria_ia.py`: embeddings BioCLIP das fotos gravadas com espécie (`BASE_DIR/memoria_ia.npz`, por Release do
  modelo) viram bônus `alfa*max exp(-beta(1-cos))` por espécie no `ClassificadorBioclip.ranking(bonus=)`. O id_worker
  lembra o embedding em RAM (`lembrar_embedding`) e a janela guarda ao gravar (`registrar_gravacao`, caminho de antes
  de renomear). Só IA local (a nuvem continua decidindo). `tests/conftest.py` troca a memória por uma temporária.
- `alfa`/`beta` PROVISÓRIOS (5 e 20): calibrar com `python tools/avaliar_memoria.py <pasta>` no `ibirder-teste`
  (fotos gravadas pelo iBirder dão a espécie pelo XMP). Cossenos imagem x imagem do BioCLIP são altos (0,6 a 0,9 entre
  fotos diferentes): beta baixo dá bônus a qualquer espécie da memória.

## iBirder Stamps (12/2026 — branch `ibirder-stamps`)

- Álbum estático online de figurinhas hospedado na conta gratuita da Cloudflare (**Workers Static Assets** via Direct Upload REST API em 6 passos; sem Node.js, Wrangler ou Git; limite gratuito de 20.000 arquivos / 25 MB por arquivo). Token criado pela Template URL oficial com permissão mínima `workers_scripts:edit`.
- Módulos em `modules/step8_stamps/`:
  - `cloudflare_client.py`: cliente REST sem Qt (`url_criar_token`, `normalizar_slug`, `verificar_token_e_conta`, `garantir_subdominio`, `publicar_ativos_estaticos`, `configurar_espaco_servidor`).
  - `stamps_album.py`: persistência em `BASE_DIR/stamps/` (`album.json` schema v2, `fotos/t/<id>.webp` ≤440 px q78, `fotos/h/<id>.webp` ≤1920 px q84, `fotos/capa/<id>_t.webp` ≤960 px q82 e `_h.webp` ≤1920 px q86, até 3 fotos próprias), selos especiais, conservação e `gerar_arquivos_album`.
  - `stamps_web.py`: templates HTML5/CSS3/JS com 5 estilos de capa (`mosaico`/m2 padrão, `caderno`/m1, `vitrine`/m3, `colecionador`/m4, `galeria`/m5), 5 aves padrão em `assets/stamps_capas/`, anti-cache (`?v=<sha256[:8]>` em CSS/JS e `data-versao` para `album.json`), Página 2 **Explorar álbum** (busca autocompletável WAI-ARIA 1.2, 6 cards em modo Limpo P1 ou Fotos P2, drill-downs) e páginas de **Taxonomia** (`#taxonomia`, `#familia`).
  - `mapa_biomas.py`: polígonos SVG simplificados dos 6 biomas terrestres brasileiros (gerados de `Geo/biomas.geojson`, sem `shapely` em runtime), servidos em `/assets/mapa_brasil.json`.
  - `familias_catalogo.py`: carregador offline de `assets/stamps_familias/` (`catalogo.json` v1: 45 ordens e 251 famílias no mundo; 32 ordens e 100 famílias no Brasil; 250 `.webp` em 200 px sem EXIF/XMP/GPS de `alchaincyf/huashu-bird-sticker`, **CC BY 4.0**, + `Mohoidae.svg` CC0/GPL v3; ver `assets/stamps_familias/LICENCA.md`). Regenerável por `tools/gerar_catalogo_familias.py`.
  - `stamps_worker.py`: threads `QThread` (`VerificarContaStampsWorker`, `ProvisionarStampsWorker`, `PublicarStampsWorker`).
- UI: `ui/widgets/painel_conta_stamps.py` (guia reutilizável de 3 passos) e `ui/dialogs/publicar_stamps_dialog.py` (`DialogoConfigurarStamps`, `DialogoPublicarStamps`).
- **Política de GPS (Opção 1 — proteção inteligente):** fotos públicas mantêm município e `latitude`/`longitude` exatas no `album.json` e EXIF/GPS (`Orientation=1`) + XMP nos WebPs; fotos protegidas (sugerido para MMA 148/2022 CR/EN/VU, CITES Anexo I ou táxon superior com espécie sensível) ocultam município, ofuscam coordenadas deterministicamente (~20 km em `lat_aprox`/`lon_aprox`) e removem todo EXIF/GPS/XMP dos WebPs. Fotos de capa personalizadas nunca levam EXIF/GPS.
- Tag XMP gravada e preservada na regravação: `iBirder|Publicacao|iBirderStamps|<id>` (`registro_ibirder.py` exibe `"Álbum iBirder Stamps"`).
- Testes e diagnóstico: `tests/test_stamps.py`, verificação `_stamps` em `core/autoteste.py` e `tools/testar_stamps.py` (somente leitura por padrão; `--publicar` envia álbum temporário e verifica HTTP 200 e privacidade GPS, mascarando segredos).

## Índice de fotos processadas (12/2026 — branch `feat/indice-fotos-processadas`, pendente de merge)

- Código presente na branch `feat/indice-fotos-processadas` (`8e81d7e0`), ainda **não mesclado** em `origin/main` nem em `ibirder-stamps`.
- `core/leitor_exif.py`: leitura completa de EXIF (IFD0, ExifIFD, GPSInfo, Interop, tags `XP*`, `UserComment`) + XMP + registro iBirder + status iBirder Stamps/iNaturalist + SHA-256 em uma passagem via Pillow (sem ExifTool, sem Qt).
- `core/indice_fotos.py`: banco SQLite local (`BASE_DIR/indice_fotos.db`, WAL, schema v1, isolado em `tmp_path` por `tests/conftest.py`), com colunas indexadas + `exif_json` completo, gestão de pastas salvas e exportação CSV.
## Índice de fotos processadas (12/2026)

- `core/leitor_exif.py`: leitura completa de EXIF (IFD0, ExifIFD, GPSInfo, Interop, tags `XP*`, `UserComment`) + XMP + registro iBirder + status iBirder Stamps/iNaturalist + SHA-256 em uma passagem via Pillow (sem ExifTool, sem Qt).
- `core/indice_fotos.py`: banco SQLite local (`BASE_DIR/indice_fotos.db`, WAL, isolado em `tmp_path` por `tests/conftest.py`), com colunas indexadas + `exif_json` completo, gestão de pastas salvas e exportação CSV.
- Identificador único para fotos movidas: `EXIFManager._gerar_comandos` gera e preserva `iBirder|Arquivo|Id|<uuid4>` no XMP; `IndiceFotos._localizar_registro_movido` relocaliza por `foto_uid` ou `hash_arquivo` (SHA-256 para fotos antigas) quando o caminho anterior não existe mais no disco (cópias com o original presente criam novo registro). Arquivos deletados ficam com `arquivo_ausente = 1`.
- `core/varredura_indice.py` e `ui/dialogs/indice_dialog.py`: varredura incremental em `QThread` (ignora ocultas/sistema/symlinks; reconciliação de ausentes em segunda passada) e janela mestre-detalhe não-modal aberta pelo cabeçalho (`btn_indice`, **Ctrl+I**).
- Detecção do iBirder Stamps em `modules/step6_persistence/registro_ibirder.py` (`extrair_publicacao_stamps`): padrão `iBirder|Publicacao|iBirderStamps|<id>` e variações XMP/EXIF.

## Mapa de branches ativas (12/2026)

Base comum: `origin/main` (`fcadcf12`, 10/12/2026, Merge PR #33 — rebranding e revisão dos layouts).

- **Não mescladas em `origin/main` (6):**
  - `ibirder-stamps` (local + remota, `4f378da0`, +7 commits): módulo completo **iBirder Stamps**.
  - `feat/indice-fotos-processadas` (local + remota, `8e81d7e0`, +1 commit): **Índice de fotos processadas** (SQLite, Ctrl+I).
  - `origin/claude/project-thread-diiepg` (remota, `2c2c28b`, +3 commits): miniaturas de volta na Trilha, botão **Pular** (**Alt+P**) na barra inferior e otimização da fila para pastas grandes.
  - `origin/claude/project-thread-jqqr52` (remota, `2afb824`, +3 commits): varredor de fotos novas em subpastas (`core/varredura_pastas.py`, `ui/dialogs/varredura_dialog.py`, **Ctrl+Shift+F**).
  - `origin/claude/project-thread-mste4l` (remota, `9e94759`, +1 commit pós-PR #33): tela de Boas-vindas do instalador com slogan e imagens em 7 escalas DPI.
  - `origin/claude/project-thread-eh6rao` (remota, `3ef8bd9`, +1 commit): versão antiga do aviso de versão instalada — **superada** por `bdfb5dd` (`q32nt0`, já na `main`). Não mesclar.
- **Já mescladas em `origin/main` (12 remotas históricas):** `dazzling-galileo-f0cka5`, `project-thread-4mwwys`, `4w9ke3`, `5xkwva`, `e8ppua`, `fmjqig`, `mr8s0e`, `q32nt0`, `y74jlc`, `yok10w`, `yowi2a`, `yz8ijh`.

## Testes

- Offline: `python -m pytest tests` (sem rede, sem Chrome).
- ExifTool: as tags Darwin Core corretas são `XMP-dwc:TaxonScientificName`, `TaxonFamily` etc.
  (estrutura `Taxon`); `XMP-dwc:ScientificName` não existe e é ignorada em silêncio.

## Documentação

- `SPEC.md`: especificação técnica consolidada (arquitetura, contratos de dados, iBirder Stamps, Índice, mapa oficial de branches, testes e build).
- `docs/memoria_desenvolvimento.md`: memória técnica portável entre sessões e diferentes IAs (linha do tempo, decisões, pendências e armadilhas).
- `guia_do_usuario.md` é exibido no app por um conversor próprio (`ui/dialogs/manual_dialog.py`):
  suporta `##`, `###`, `### [ETAPA n] título` (card), listas `-`/`1.`, `> aviso`,
  `> **DICA PRO:** ...`, `---`, links `[texto](https://...)`, `código`, **negrito** e *itálico*.
  Não suporta tabelas.
- `manual_apis_nuvem.md` é exibido com o Markdown nativo do Qt (suporta tabelas e links).
- Histórico em `CHANGELOG.md`; versão única em `core/config.py` (`APP_VERSION`).

## Convenções

- Textos, comentários e mensagens de commit em português.
- `config.json` (chaves de API do usuário) nunca deve ser versionado; use `config.example.json`.

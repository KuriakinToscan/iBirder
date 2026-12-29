# Histórico de versões

## v2.0 (29/12/2026)

### Nova interface — Tela Inicial A2 + 3 novos layouts de identificação
- **Tela Inicial A2 — Coluna Lateral Editorial** (`ui/telas/tela_inicial.py`): fotografia `gralha.webp` ancorada à direita via `QPainter` com 3 camadas de *scrim*, lockup branco oficial + `v2.0`, botão *Configurações*, título *"Bem-vindo ao iBirder"* em destaque, 4 cards compactos só com título em repouso (*Identificar espécie* com *drag-and-drop*, *Indexar imagens*, *Publicar imagens*, *Ajuda*) + linha fixa de descrição no hover/foco (vazia em repouso, `0 px` de *layout shift*), rodapé centralizado com repositório/licença/autor/ano e pílula da espécie no canto inferior direito.
- **3 novos layouts substituindo os 6 legados** (`ui/layouts/`, selecionáveis em *Configurações*):
  - **Estúdio Fotográfico (`estudio`, M1 — padrão):** palco amplo com toggle *Foto única* ↔ *Comparar com referência*, inspetor em 3 abas (*Identificação*, *Ficha*, *Local e Sons*) e tira inferior da fila + ações.
  - **Trilha Fluida (`trilha_fluida`, M2):** assistente moderno em 4 passos no topo (*Foto*, *Conferir*, *Conhecer*, *Gravar*).
  - **Mesa de Luz Unificada (`mesa_luz_unificada`, M3):** estação contínua em 3 colunas via `QSplitter` com fila vertical retrátil, comparação lado a lado e inspetor fixo.
- **Migração segura de configuração** (`core/config.py`): todos os IDs legados (`guiado`, `trilha`, `cartoes`, `foco`, `completo`, `compacto`, `ficha`, `mesa`, `quadro`, `mesa_luz`) são migrados automaticamente para seus sucessores.
- **Paletas suavizadas (WCAG 2.2 AA verificado):** **Escuro *ardósia-mata*** (`#161F1E` / `#1E2A28` / `#263633`, padrão) e **Claro *off-white mineral*** (`#E6EAE8` / `#F2F5F3` / `#E1E7E4`) em `core/temas.py`; tokens da Tela Inicial centralizados em `CORES_TELA_INICIAL`.
- **Cabeçalho e ações:** botão **`← Início`** e alternador rápido **Claro/Escuro** em `ui/widgets/cabecalho.py`; botão de publicação renomeado para **`Publicar iBirder Stamps`**; botão **iNaturalist** suprimido temporariamente (aguardando registro do `INAT_APP_ID`).
- **Correção de lint e teste:** removida chave duplicada `("Publicacao", "iBirderStamps")` em `modules/step6_persistence/registro_ibirder.py`.

## Próxima versão (em desenvolvimento)

### iBirder Stamps — álbum online de figurinhas (`branch ibirder-stamps`, `435f99e`..`4f378da`)
- **Publicação direta na Cloudflare (Workers Static Assets)** (`modules/step8_stamps/cloudflare_client.py`, `stamps_worker.py`): cria e atualiza o álbum online na conta gratuita do usuário via Direct Upload REST API em 6 passos (sem Node.js, Wrangler ou Git; até 20.000 arquivos e 25 MB/arquivo), com Template URL de token com permissão mínima (`workers_scripts:edit`).
- **Configuração e confirmação no app** (`ui/widgets/painel_conta_stamps.py`, `ui/dialogs/publicar_stamps_dialog.py`): guia em 3 passos (criar conta/chave, conectar conta e subdomínio `*.workers.dev`, escolher capa) e diálogo de conferência antes de colar cada figurinha. A tag `iBirder|Publicacao|iBirderStamps|<id>` é gravada na foto original e preservada em regravações futuras (`registro_ibirder.py` exibe `"Álbum iBirder Stamps"`).
- **5 estilos de capa e fotos próprias** (`modules/step8_stamps/stamps_web.py`, `stamps_album.py`): estilos `mosaico` (`m2`, padrão), `caderno` (`m1`), `vitrine` (`m3`), `colecionador` (`m4`) e `galeria` (`m5`), reproduzindo fielmente os mockups com 5 aves padrão embarcadas em `assets/stamps_capas/` (`papagaio.webp`, `gralha.webp`, `tucano.webp`, `saira.webp`, `sabia.webp`). Suporte a **1–3 fotos de capa próprias** (sem EXIF/GPS) ou foto de figurinha, e anti-cache por SHA-256 curto (`?v=...` em CSS/JS e `data-versao` para `album.json`).
- **Página 2 — Explorar álbum e mapa offline de biomas** (`modules/step8_stamps/mapa_biomas.py`): busca autocompletável WAI-ARIA 1.2, 6 cards em modo Limpo (P1) ou Fotos (P2), drill-downs e mapa vetorial SVG simplificado offline dos 6 biomas terrestres brasileiros (`/assets/mapa_brasil.json`, gerado de `Geo/biomas.geojson` sem `shapely` em runtime).
- **Política de GPS — Opção 1 (proteção inteligente):** figurinhas públicas preservam município e `latitude`/`longitude` exatas no `album.json` e EXIF/GPS (`Orientation=1`) + XMP nos WebPs; figurinhas protegidas (sugerido para espécies ameaçadas MMA 148/2022, CITES Anexo I ou táxons superiores com espécie sensível) ocultam município, ofuscam coordenadas deterministicamente (~20 km em `lat_aprox`/`lon_aprox`) e removem todo EXIF/GPS/XMP dos WebPs.
- **Página de Taxonomia — ordens e famílias com carimbo** (`modules/step8_stamps/familias_catalogo.py`, `tools/gerar_catalogo_familias.py`, `assets/stamps_familias/`): visões `#taxonomia` e `#familia`, catálogo offline `catalogo.json` v1 com **45 ordens e 251 famílias** (32 ordens e 100 famílias no Brasil, filtro "Somente Brasil"), 250 ícones `.webp` em 200 px sem EXIF/XMP/GPS (`alchaincyf/huashu-bird-sticker`, CC BY 4.0) e `Mohoidae.svg` (CC0/GPL v3).
- **Testes, autoteste e diagnóstico:** `tests/test_stamps.py`, checagem `_stamps` em `core/autoteste.py` (valida 5 capas, Página 2, Taxonomia, mapa, logos, Figtree e GPS Opção 1) e `tools/testar_stamps.py` (diagnóstico real Cloudflare com mascaramento de segredos).

### Índice de fotos processadas e varredura de pastas (`branch feat/indice-fotos-processadas`, `8e81d7e0` — pendente de merge)
- **Índice local em SQLite** (`core/indice_fotos.py`, `BASE_DIR/indice_fotos.db`, modo WAL): registra fotos gravadas, renomeadas ou publicadas, acessível pelo botão do cabeçalho ou por **Ctrl+I** (`ui/dialogs/indice_dialog.py`).
- **Leitura completa de EXIF/XMP** (`core/leitor_exif.py`): tabela ordenável com busca livre (inclusive dentro do EXIF) + painel de detalhes com prévia, árvore agrupada/pesquisável de todos os campos EXIF/XMP e exportação CSV.
- **Detecção do iBirder Stamps:** `extrair_publicacao_stamps` (`registro_ibirder.py`) reconhece `iBirder|Publicacao|iBirderStamps|<id>` e variações XMP/EXIF.
- **Varredura incremental e rastreamento de movidas** (`core/varredura_indice.py`): varredura recursiva em `QThread` (ignora ocultas/sistema/symlinks), identificador estável `iBirder|Arquivo|Id|<uuid4>` + fallback SHA-256 para relocalizar fotos movidas (cópias criam novo registro) e marcação `arquivo_ausente = 1` para apagadas.

### Outras frentes em branches paralelas (pendentes de merge na `main`)
- **Fila de fotos na Trilha** (`origin/claude/project-thread-diiepg`, `2c2c28b`): miniaturas de volta na Trilha, botão **Pular** (**Alt+P**) na barra inferior, moldura na foto aberta e verificador em duas passadas mais leve para pastas grandes.
- **Varredor de fotos novas em subpastas** (`origin/claude/project-thread-jqqr52`, `2afb824`): *Ajuda → Procurar fotos novas em pastas...* (**Ctrl+Shift+F**, `core/varredura_pastas.py`, `ui/dialogs/varredura_dialog.py`) lista subpastas com fotos sem registro do iBirder.
- **Instalador — Boas-vindas em 7 escalas DPI** (`origin/claude/project-thread-mste4l`, `9e94759`, pós-PR #33): `DisableWelcomePage=no`, textos com o slogan e imagens do assistente de 100% a 250%.
- **Nota:** `origin/claude/project-thread-eh6rao` (`3ef8bd9`) é versão antiga do aviso de versão instalada, **superada** por `bdfb5dd` (`q32nt0`, já na `main`).
### Índice de fotos processadas e varredura de pastas
- **Índice local em SQLite** (`core/indice_fotos.py`, `BASE_DIR/indice_fotos.db`): registra automaticamente cada foto gravada, renomeada ou publicada no iBirder, acessível pelo botão do cabeçalho ou por **Ctrl+I** em paralelo à janela principal (`ui/dialogs/indice_dialog.py`).
- **Todos os dados EXIF e XMP** (`core/leitor_exif.py`): tabela ordenável com busca livre (inclusive dentro do EXIF) + painel de detalhes com prévia, link direto para abrir a imagem, **Mostrar na pasta**, **Abrir no iBirder**, árvore agrupada e pesquisável com todos os campos EXIF/XMP salvos localmente e **Exportar CSV**.
- **Detecção do iBirder Stamps**: reconhece automaticamente pelas tags EXIF/XMP da foto (`iBirder|Publicacao|iBirderStamps|<id>` e variações) se a imagem já foi publicada no **iBirder Stamps**, com selo visual, contagem no resumo e filtro dedicado. A tag de publicação é preservada ao reprocessar a foto.
- **Varredura incremental de pastas** (`core/varredura_indice.py`, `VarreduraPastasDialog`): percorre recursivamente as pastas indicadas pelo usuário em `QThread` (sem seguir links simbólicos, ignorando pastas ocultas/de sistema), pula arquivos inalterados e permite interromper com **Parar**.
- **Rastreamento de fotos movidas e apagadas**: grava identificador único estável `iBirder|Arquivo|Id|<uuid>` (preservado no reprocessamento) e calcula SHA-256 para fotos antigas. Se uma imagem for movida de pasta (ou movida e editada), a varredura atualiza apenas a nova localização no mesmo registro do banco; cópias mantêm o original; arquivos apagados são marcados como ausentes (**Verificar arquivos** / **Limpar ausentes**).

### Marca nova e revisão dos layouts (rebranding de 12/2026)
- **Logo novo**: a ave do logo original, agora pousada num galho com folha, ao lado do nome. Ícone do Windows
  (quadrado teal com a ave em branco, 16 a 256 px), pino do mapa e imagens do instalador com a marca. O logo segue
  o modo claro/escuro (uma cor no Alto contraste). Saíram os logos recoloridos por paleta e o pino de 4,4 MB.
- **Instalador com a tela de Boas-vindas da marca**: painel teal com o logo e o slogan no texto, como no mockup
  aprovado (o Inno Setup esconde essa tela por padrão). Imagens do assistente em 7 escalas (100% a 250%), sem
  esticar no Inno Setup 6.6+, que amplia o assistente a 120%.
- **Cabeçalho de 56 px** (antes ~97 px) com o slogan ao lado do logo quando há espaço.
- **Gravar sempre à vista** no Painel completo; "Nova identificação" longe do Gravar em todos os layouts.
- **Uma só ação em destaque por tela**: o cartão sugerido ganha borda, o "É esta" fica vazado e a espécie
  confirmada vira o selo "✓ Escolhida"; nos layouts com cartões, sem os chips que repetiam a lista.
- **Nome popular em português** nos cartões de candidatas.
- **Proteção do trabalho**: recomeçar, abrir ou arrastar outra foto perguntam antes de descartar uma conferência
  não gravada; o foco inicial não cai mais no botão Recomeçar.
- **Acessibilidade**: nome para o Narrador nos botões só de ícone; ordem do Tab pela tarefa nos 6 layouts; barra de
  rolagem de 12 px com contraste de 3:1; convite do mapa sem local que cabe no mapa.
- **Trilha em janela estreita** (< 1100 px): sem a coluna das etapas, para comparar as fotos lado a lado.
- **Licença da marca**: nome, logo e ícone com todos os direitos reservados (`assets/marca/LICENCA.md`); o código
  segue GPL v3.

### Estilo e textos mais claros (revisão de estilos de 08/12/2026)
- **Foco visível**: todo botão, campo, lista e caixa de marcação mostra um anel de 2 px quando recebe o foco do teclado (antes, nenhum mostrava).
- **Botão principal distinto**: no Off-White os botões comuns eram iguais ao principal; agora o comum é contornado e só a ação principal é cheia, em todas as paletas. Contornos de botões e campos com contraste de 3:1; botões com 32 px de altura em todas as paletas.
- **Texto mínimo de 12 px** (havia 21 textos com 10 e 11 px) e itálico só no nome científico.
- **Certeza dita pela origem**: "Confirmada pela nuvem", "Sugestão a conferir", "Inconclusiva" ou "Só até o nível de gênero", com o percentual inteiro ao lado ("94%" em vez de "94.3% (BioCLIP (Local))"); o modelo aparece no tooltip.
- **Rótulos em linguagem comum**: "Sua foto", "Referência", "Identificação", "Ver origem da foto", "Gravar na foto"; maiúscula só na primeira palavra; sem caixa alta. Slogan novo no cabeçalho: "Identifique e organize suas fotos de aves".
- **Links externos discretos** (WikiAves, eBird, Google, Lens, origem da foto) como links com ícone, separados das ações.

### Fila de fotos: miniaturas de volta na Trilha e Pular na barra inferior
- **Correção**: depois de passar pela Mesa de luz com a fila vazia, a Trilha (e o Foco) mostravam a fila sem nenhuma foto, só com o resumo no meio do painel. A tira escondia a lista e as outras vistas não a mostravam de novo (`PainelFila.definir_vista`).
- **Pular na barra inferior da Trilha** (ao lado do Continuar, **Alt+P**): aparece com uma pasta aberta, nas etapas 1 a 5 enquanto a foto não foi gravada; depois de gravar, o Continuar já é "Próxima foto". Desabilitado quando não há outra pendente. Na Trilha, o Pular do painel sai (um só por tela); no Foco e na Mesa de luz continua no painel.
- **Foto aberta com moldura** na cor de destaque do tema, além do ▶ e do negrito.
- **Pastas grandes mais leves**: os registros do iBirder são lidos primeiro (a primeira pendente abre sem esperar as miniaturas); as miniaturas vêm depois, começando pelas que estão à vista (e as que entram à vista ao rolar). Cada miniatura é guardada no tamanho exibido vezes a escala da tela (136 a 272 px), sem moldura transparente: de 4 a 6 vezes menos memória numa tela a 100% (antes, 296 KB por foto, ~150 MB para 500 fotos).
### Procurar fotos novas em pastas
- **Novo: Ajuda → Procurar fotos novas em pastas... (Ctrl+Shift+F)**: escolhida uma pasta, o iBirder percorre todas as subpastas e lista as que têm fotos JPG/PNG sem registro do iBirder, com **Fotos novas**, **Já processadas** e **Total** (colunas ordenáveis). **Abrir na fila** leva a pasta para a fila (Trilha, Mesa de luz e Foco); **Mostrar no Explorador** abre no Windows.
- Critério de processada: o mesmo da fila (`registro_ibirder.ler_registro`: palavras-chave `iBirder|...` no XMP ou o comentário "Registrado via iBirder"). Foto que não abre conta como nova.
- A busca roda numa thread (a janela não trava), mostra o progresso, pode ser interrompida e continua quando uma pasta não pode ser lida (listada no fim). Ignora pastas ocultas e de sistema e não segue links nem junções de pasta (evita voltas infinitas). Só lê metadados: nada é identificado nem gravado.
- Código sem Qt em `core/varredura_pastas.py`; diálogo em `ui/dialogs/varredura_dialog.py`; testes em `tests/test_varredura_pastas.py`.

### A IA local aprende com as fotos gravadas
- **Memória das fotos conferidas** (`core/memoria_ia.py`): ao gravar uma foto com espécie, o embedding de imagem do BioCLIP (512 números, ~1 KB) vai para `memoria_ia.npz` na pasta de dados do usuário. Na identificação local seguinte, cada espécie já confirmada ganha um bônus nos logits proporcional à semelhança com a foto confirmada mais parecida: `alfa x exp(-beta x (1 - cosseno))` (adaptador de cache sem treino, no estilo do Tip-Adapter). Nada de treino, download ou modelo novo; o instalador não cresce.
- Só espécie confirmada entra (gênero, família e ordem não); foto gravada de novo troca a espécie; até 50 fotos por espécie (as mais antigas saem) e 20 mil no total. Espécie confirmada fora da lista do Brasil passa a ser candidata. A memória vale para um modelo: com outra Release de modelo, a antiga é guardada à parte.
- **Configurações → Identificação**: "Aprender com as fotos que eu gravar" (ligado por padrão; `ia_memoria` no `config.json`), contagem de fotos e espécies e **Zerar memória**.
- **Parâmetros PROVISÓRIOS** (`alfa` 5, `beta` 20; `ia_memoria_alfa`, `ia_memoria_beta`), escolhidos para só pesar fotos muito parecidas: ainda sem medição com fotos reais. Nova ferramenta `tools/avaliar_memoria.py` simula o uso (fotos em ordem de data; cada uma identificada com a memória das anteriores e depois "gravada"), separa "primeira foto da espécie" de "espécie já vista", compara com McNemar e simula erro do usuário (`--erro-usuario`).

### Busca pelo nome popular
- **Campo Nome Científico (Ctrl+K) aceita o nome popular em português**, além do científico e do inglês, sem acento, caixa ou hífen ("joao de barro", "bem te vi", "barro"). A sugestão mostra `Turdus rufiventris — Sabiá-laranjeira`; quando casa um nome alternativo ou o inglês, ele aparece entre parênteses (`Asio stygius — Mocho-diabo (Coruja-diabo)`).
- **Ordem**: nome igual, depois as registradas no Brasil, depois "começa com" e, no empate, as mais observadas no Brasil ("sabiá" traz sabiá-laranjeira, sabiá-do-campo, sabiá-barranco, sabiá-poca).
- **Enter ou lupa sem escolher sugestão**: nome popular ou inglês de uma só espécie vira o nome científico (antes, "bem-te-vi" ou "Great Kiskadee" eram buscados como nome científico e o WikiAves não achava nada). Nome de várias espécies, parcial ou genérico ("sanhaço", "periquito") só abre a lista para escolher.
- **Dados**: `aves_registradas_brasil.csv` ganhou `nome_popular` e `nomes_alternativos` (iNaturalist, `locale=pt-BR`, lugar Brasil 6878; 1.753 das 1.759 espécies com nome), +~45 KB, gerados por `tools/atualizar_listas_conservacao.py brasil` em 28/11/2026 (a lista mudou 6 espécies por atualização taxonômica do iNaturalist). O nome da ficha continua vindo do WikiAves; o embarcado só serve para buscar. Respostas da nuvem não são casadas com nome em português.

### Identificação ao menor táxon possível
- **"Gênero sp." quando a espécie não dá para separar**: sem nuvem, a IA local soma as probabilidades das espécies de cada gênero, família e ordem (`modules/step1_identity/hierarquia.py`) e propõe o menor táxon que atinge o limiar do seu nível. Ex.: três *Sporophila* com 40%, 30% e 22% viram **Sporophila sp.** (92%), com as espécies do gênero como candidatas para quem souber refinar. Espécie segura, ou nenhum táxon seguro, segue como antes (sugestão a conferir ou inconclusiva).
- **Limiares PROVISÓRIOS**, ainda sem medição com fotos reais: 0,90 para espécie, gênero e família e 0,95 para ordem, temperatura 1,0. Ficam no `config.json` (`ia_limiares_rank`, `ia_temperatura`; `ia_menor_taxon: false` desliga) até a avaliação no `ibirder-teste` indicar os definitivos.
- **iNaturalist**: se a melhor espécie vier com menos de 70% e o ancestral comum (`common_ancestor` do `score_image`) for um gênero, família ou ordem de ave com pelo menos 80%, o resultado é esse ancestral (provisórios; `inat_limiar_especie`, `inat_limiar_ancestral`). Antes o app descartava o ancestral.
- **Etapas 2 a 6 acima de espécie**: sem WikiAves, IUCN, listas MMA/CITES e sons (são de espécie; a categoria de uma espécie nunca passa para o gênero); taxonomia pelo eBird embarcado, geografia da foto e mapa do GBIF do táxon continuam. A busca do iNaturalist (`taxon_service`) procura no rank certo, o que serve a foto de referência e a publicação, que aceita gênero, família ou ordem.
- **Gravação**: `XMP-dwc:TaxonScientificName` com o táxon, `XMP-dwc:TaxonRank` (species, genus, family, order), `XMP-dwc:IdentificationQualifier` "sp." no gênero (nomes conferidos no ExifTool embarcado), título "Sporophila sp." e `iBirder|Taxonomia|Rank`. Nome do arquivo: `SporophilaSp_aaaammdd`.
- **Publicação no iNaturalist**: localização ocultada sugerida quando o gênero, a família ou a ordem inclui espécie CR, EN ou VU da Portaria MMA 148/2022 ou do Anexo I da CITES.
- **Busca (Ctrl+K)** sugere também gêneros e famílias ("Sporophila sp. — gênero (40 espécies)"); "Sporophila sp." digitado vira o gênero.
- Cartões, Trilha e diálogo de publicação mostram "Sporophila sp." e "Só o gênero".

### Identificação ao menor táxon possível (etapa 1: medição)
- **Avaliação por nível taxonômico** em `tools/avaliar_identificacao.py`: nos modos `brasil`, `bioclip-misto`, `litert-int8d` e `litert-mundo`, gênero, família e ordem recebem a soma das probabilidades das suas espécies candidatas. O relatório traz a temperatura que melhor calibra as probabilidades (menor perda logarítmica), o acerto de cada nível, a tabela de limiares por nível e a cascata espécie → gênero → família → ordem com a precisão-alvo em cada nível. Compara também "gênero de maior soma" com "gênero da espécie top-1" (McNemar). Novo `tools/avaliacao_por_rank.csv`.
- Módulo `modules/step1_identity/hierarquia.py` (taxonomia do eBird embarcado, soma por rank, temperatura e decisão), ainda sem uso no app: entra na próxima etapa, com os limiares medidos.

### Correções de diagramação (layouts)
- **Mesa de luz: sua foto e a referência do mesmo tamanho**: os dois cards ficam lado a lado, quadrados e com o mesmo lado (o maior que cabe), com Abrir fonte e Google Lens embaixo da referência (`ParFotos`). Antes a foto era grande e a referência pequena, com um vazio entre elas.
- **Descrição e Etimologia não cortam mais o texto**: a altura da caixa segue o texto na largura que ela tem agora (`TextoAutoAltura` em `ui/widgets/componentes_layout.py`); antes era calculada só quando o texto chegava e, se o painel mudava de largura depois (página da Trilha, gaveta, troca de layout), as últimas linhas sumiam.
- **Sem cards esticados**: no Painel completo, fotos, descrição e conservação ficam no topo da célula e a sobra de altura vai para o fim das colunas (antes o título boiava no meio do card e havia um vazio grande acima da descrição). O mesmo nas colunas da Mesa de luz e do Foco.
- **Ficha compacta**: as duas fotos e os botões cabem na coluna (`ColunaFotos`); antes a segunda foto saía da tela. Lens e Fonte ficam um embaixo do outro, sem cortar o texto.
- **Mesa de luz**: a referência, Abrir fonte e Google Lens ficam numa coluna ao lado da foto, que fica centralizada (antes flutuavam por cima dela e a cobriam em janela estreita). Sem fotos na fila, a tira mostra só a barra de botões.
- **Foco**: o resultado e a fila viram colunas ao lado da foto; antes a faixa do resultado cobria quase metade da foto e ficava por cima da ficha aberta.
- **Cartões**: a foto de referência aparece inteira, com altura proporcional ao cartão (antes era recortada numa faixa e a ave perdia cabeça e cauda); na linha compacta, o nome fica numa linha com reticências; a dica sai do nome e vai para a foto; na etapa 1, o quadro de soltar a foto ocupa a altura disponível.
- **Trilha, etapa Conferir**: em janela estreita, sua foto e a referência ficam uma embaixo da outra (a referência era cortada à direita).
- **Mapa**: em mapa pequeno (menos de 520 x 480 px), o seletor de camadas vira o ícone do Leaflet e a legenda da densidade fica compacta.
- Testes novos em `tests/test_diagramacao.py` (sobreposição, corte e bordas em 1920, 1366 e 1000 px).
- **Fila de fotos com cartões iguais** (Mesa de luz e Trilha): cada foto é um cartão do mesmo tamanho, com a miniatura quadrada (a foto inteira, retrato ou paisagem), um selo da situação no canto (✓ gravada, ▶ aberta, » pulada) e duas linhas: o nome do arquivo e a espécie (ou a situação). Antes as miniaturas tinham tamanhos diferentes e a situação ficava cortada embaixo da foto, sem o nome do arquivo.
- **Mais espaço para a fila na Mesa de luz**: a barra (Abrir pasta, resumo, Ir para a próxima ao gravar, Pular) fica numa linha acima das miniaturas, que usam a largura toda; a referência encolhe em janela baixa para a tira caber. As miniaturas da tira crescem com a altura da janela (12%, de 88 a 136 px): iguais em notebook, maiores em monitor grande.
- **Cartões das candidatas após busca manual**: ao pesquisar outra espécie pelo nome, o cartão da sugestão da IA deixava de estar certo mas continuava em destaque (borda e "✓ É esta"). Agora o destaque segue a espécie em conferência: vai para o cartão dela se for uma das candidatas, ou sai de todos.
- **Foco sem nada por cima da foto**: a ficha da espécie deixou de ser uma gaveta sobre o palco e passou a ocupar a coluna da direita, que se alarga (36% da janela) enquanto a foto encolhe e continua inteira. Com a ficha fechada, a coluna mostra a identificação e as candidatas (antes ficava vazia). "? Atalhos" foi para uma barra acima da foto, e em janela estreita (menos de 1500 px) a fila começa recolhida no botão "Fila" (tecla F).

### Removido
- **Layout Quadro da sessão**. Quem o usava passa a abrir na **Mesa de luz**, que também trabalha a pasta inteira (`LAYOUTS_RENOMEADOS` em `core/config.py`). Saíram junto a vista "colunas" da fila e a lista de sessões anteriores, que só apareciam nele (a última pasta aberta continua lembrada).

## v1.6 (em desenvolvimento)

### Novidades
- **Modo claro e escuro**: em **Configurações > Aparência > Modo**, o padrão **Igual ao Windows** acompanha o modo do sistema e troca sozinho com o iBirder aberto (sinal `colorSchemeChanged` do Qt 6.5+; sem resposta do Qt, lê o registro do Windows). **Claro** e **Escuro** fixam o modo. Logo, ícones do topo, barra de título e os controles do mapa seguem o modo; o mapa em si (OpenStreetMap ou satélite), os pinos e as cores de densidade do GBIF ficam como sempre foram.
- **Paletas de cores**: além de Off-White, Clean e Clássico, que ganham versão escura e não mudam no modo claro, entram **Gralha-azul**, **Sabiá** e **Alto contraste** (contraste mínimo de 7:1). As Configurações mostram uma amostra de cada paleta no modo em uso.
- **Layout Trilha** (`ui/layouts/trilha.py`): assistente em cinco etapas (escolher a foto, identificar, conferir a espécie, conhecer a ave, gravar e publicar), com a trilha à esquerda, título em forma de pergunta e um botão principal por tela. A etapa da identificação leva a trilha adiante sozinha e limita até onde dá para avançar; **Voltar** (Alt+←) só troca de página. A primeira etapa traz a fila da pasta em grade. É o layout padrão de quem instala agora; quem atualiza mantém o que usava (um `config.json` sem a chave `"layout"` continua no Painel completo).
- **Layout Cartões de escolha** (`ui/layouts/cartoes.py`): a sua foto ao lado das três espécies mais prováveis, cada uma num cartão com a foto de referência do iNaturalist (foto padrão do táxon, com crédito e licença), nome popular, família, se tem registro no Brasil e a certeza da IA. **É esta** na espécie já aberta só confirma, sem nenhuma consulta nova; em outra, faz a busca manual, como digitar o nome. Depois abre a ficha, com mapa, Gravar e Publicar. As fotos ficam em cache no disco (`temp/candidatas/`) e, sem rede, o cartão aparece sem foto. Nenhum acesso a mais ao WikiAves.
- **Trilha com cartões**: na etapa Conferir, as candidatas aparecem em linhas compactas sob o resultado, e **É esta** (ou **Sim, é esta**) confirma e segue para Conhecer a ave.
- **Layout Mesa de luz** (`ui/layouts/mesa_luz.py`): a foto grande no palco, com a referência flutuando ao lado, a fila da pasta numa tira embaixo e um inspetor à direita com a identificação e seções que abrem uma por vez (outras sugestões em cartões, sobre a espécie, classificação e conservação, local e mapa, sons). As setas **←** e **→** abrem a foto anterior ou a seguinte da pasta (num campo de texto continuam movendo o cursor). Cabe em 1366 x 768 sem rolagem horizontal.
- **Layout Quadro da sessão** (`ui/layouts/quadro.py`): a pasta aberta em quatro colunas (**Na fila**, **Conferindo agora**, **Gravadas** e **Puladas**), com o resumo da saída (espécies distintas e fotos gravadas, contando as que já tinham registro). A foto aberta vai para uma gaveta à direita, com as abas **Conferir** (fotos, resultado e candidatas) e **Ficha**; ao gravar, o cartão muda de coluna. As pastas abertas antes aparecem como **Sessões anteriores**, para reabrir com um clique. A sessão é só a pasta: nenhum arquivo novo é criado nela.

- **Layout Foco** (`ui/layouts/foco.py`): a foto ocupa a janela (`ui/widgets/palco_foto.py`, com zoom pela roda do mouse ou por + − 0 e arrasto), o resultado flutua numa faixa com **Ficha ›** e **Gravar**, e a ficha entra numa gaveta pela direita (Comparar, Sobre, Classificação, Mapa, Sons). Com pasta aberta, a fila aparece à esquerda (**F** esconde). Atalhos: **I** ficha, **←**/**→** foto vizinha, **Esc** fecha, **?**/**F1** lista os atalhos. Ctrl+K continua sendo a busca de espécies (não há paleta de comandos).
- **Diálogo de gravação mais claro**: campos em grupos (Espécie, Taxonomia, Conservação, Localização), linha inteira clicável e destacada quando marcada, valor com quebra de linha, contador de campos e botões **Marcar todos** / **Desmarcar todos**.
- **Animações**: opção em **Configurações > Aparência** (`"animacoes"` no `config.json`, ligada por padrão) para a gaveta abrir sem deslizar.

### Alterações
- **Instalador avisa da versão já instalada e fala português**: antes de começar, mostra a versão instalada e a nova e pergunta se deseja atualizar (ou reinstalar a mesma versão, ou voltar para uma mais antiga, com **Não** como padrão). Na atualização, não pergunta a pasta de novo, para não deixar uma segunda cópia, e a tela **Pronto para instalar** mostra as duas versões. Todas as telas passam a ser em português do Brasil (tradução oficial do Inno Setup); antes eram em inglês. Configurações e chaves (`%APPDATA%\iBirder`) são mantidas.
- **Fotos grandes aparecem no card**: fotos acima de ~67 megapixels (comum em imagens ampliadas na edição) passavam do limite de 256 MB do Qt e o card ficava vazio, com a identificação rodando. Agora a foto é lida já reduzida (lado maior de 4096 px), com o Pillow como reserva (`carregar_pixmap` em `ui/custom_widgets.py`).
- **Sem janela cmd ao gravar**: o ExifTool (gravação na foto) e o chromedriver (WikiAves) rodam sem abrir a janela do console do Windows (`core/processos.py`, `CREATE_NO_WINDOW`).
- **Caixas de seleção com ✓**: em todo o app, a caixa marcada mostra o ✓ (e o botão de opção, o ponto) sobre a cor de destaque; antes só mudava a cor, e no modo escuro a caixa marcada parecia vazia.
- **Temas viram paleta x modo** (`core/temas.py`): cada paleta declara as cores-base de cada modo e o resto é derivado (`derivar_tokens`), podendo ser sobrescrito. Os testes conferem contraste de 4,5:1 (7:1 no Alto contraste) nas 12 combinações, incluindo texto sobre o item selecionado e sob o mouse. O `config.json` ganha `"modo"` (`sistema`, `claro` ou `escuro`); a paleta continua na chave `"tema"`, então configurações antigas abrem sem mudança.
- **Logos das paletas** em PNG de 256 cores (6 a 10 KB cada, antes 80 KB), gerados por `python tools/gerar_logos.py` para cada paleta e modo.
- **Configurações em abas**: "Aparência" (modo, paleta e layout, com uma miniatura de cada layout) e "Identificação e nuvem". A fila de fotos ganha as vistas em lista, tira e grade, e entram os componentes comuns dos layouts novos (`ui/widgets/componentes_layout.py`: seção recolhível, rodapé de ações, sobreposição e gaveta).
- **Ctrl+S e Ctrl+Shift+O** levam à página do botão ou da fila quando o layout os guarda numa etapa (Trilha), em vez de não fazer nada.
- **Fluxo guiado e Mesa de trabalho saem**: a Trilha e a Mesa de luz fazem o mesmo trabalho com mais recursos. Quem usava um deles passa ao sucessor sozinho ao abrir (`LAYOUTS_RENOMEADOS` em `core/config.py`: `guiado` → `trilha`, `mesa` → `mesa_luz`). As Configurações listam os layouts da v1.6 primeiro.
- **Versão 1.6** em `core/config.py` (`APP_VERSION`).
- **Mapa: pinos dos cantos visíveis de saída**: as gravações encontradas aparecem no mapa, numeradas como na lista de sons, sem precisar marcar **Vocalizações** no seletor de camadas (que continua servindo para escondê-las).
- **Troca de layout sem erro**: os controles do layout que sai são apagados antes de montar o novo, e as conexões com o estado e a fila (que continuam vivos) usam métodos em vez de funções anônimas; antes, um sinal emitido durante a troca podia chegar a uma sobreposição já apagada ("Internal C++ object already deleted").
- **Fila de fotos**: clicar duas vezes na foto que já está aberta não a abre de novo (antes refazia a identificação e as consultas); no Quadro, reabre a gaveta. As pastas recentes ficam nas configurações locais do Qt, junto com a última pasta aberta (não no `config.json`). Os testes passam a usar um arquivo de configurações temporário.

## v1.5 (em desenvolvimento)

### Novidades
- **Nova IA local: BioCLIP** (imageomics/bioclip, licença MIT), no lugar do MobileNetV2 "Birds V1". Ela reconhece pelo nome científico e em inglês todas as cerca de 1.760 aves com registro no Brasil (o modelo antigo conhecia ~230) e, para fotos com GPS fora do Brasil, as ~11 mil espécies do catálogo eBird. Em 300 fotos do iNaturalist de 210 espécies no Brasil, acertou a espécie na 1ª opção em 46,7% das fotos, contra 16,3% do modelo antigo (111 x 7 fotos discordantes, McNemar p < 0,001); nas espécies que o modelo antigo conhecia, empatou (59,5% x 59,0%). Roda no computador, sem internet, em cerca de 0,1 s por foto (LiteRT, INT8 dinâmico, 88 MB). O instalador cresce cerca de 85 MB. Quem roda pelo código-fonte baixa o modelo (~90 MB, conferido por SHA-256) na primeira identificação.
- **Avaliação da IA local** (`tools/avaliar_identificacao.py`, ferramenta de manutenção): roda o modelo em uma pasta de fotos de espécie conhecida (planilha `arquivo;especie` ou o nome gravado pelo iBirder) e relata o acerto top-1 e top-3 com intervalo de confiança de 95%, a comparação entre a foto com borda e a foto espremida (teste exato de McNemar) e a tabela de limiares de confiança. Nenhuma foto é alterada nem enviada.
- **Avaliação: prior Brasil e foto espelhada**: o relatório compara, nas mesmas fotos, a IA como está no app com três variantes (média com a foto espelhada; só espécies registradas no Brasil, com as probabilidades renormalizadas; as duas juntas) e com a foto em letterbox, cada uma contra o app pelo teste exato de McNemar. Nada muda no app até a medição.
- **Avaliação: BioCLIP** (`--bioclip`, só no ambiente de teste, com `open_clip_torch` e `torch`): compara o BioCLIP (ViT-B/16, licença MIT) sem treino, entre as aves registradas no Brasil, com nomes científicos e com nome científico e inglês, e com os pesos em FP16 (172 MB) e em INT8 por canal (87 MB), e mostra o tempo médio por foto e o tamanho de cada modelo.
- **BioCLIP em LiteRT** (`tools/converter_bioclip_litert.py`, roda no GitHub Actions: workflow "Converter BioCLIP"): converte o codificador de imagem para `.tflite` com pesos INT8 por canal (só pesos e INT8 dinâmico, ~88 MB cada), confere contra o PyTorch e grava os textos das 1.759 aves do Brasil. A avaliação lê a pasta com `--bioclip-litert` usando só o `ai-edge-litert` do app e mede acerto, tempo e tamanho reais.
- **Amostra do iNaturalist para a avaliação** (`tools/amostra_inaturalist.py`, ou `--baixar-inat N` na avaliação): baixa fotos de aves do Brasil em grau de pesquisa e licença aberta (CC0, CC BY, CC BY-NC), observadas desde 2023, no máximo 2 por espécie, com `especies.csv` e `creditos.csv` (observação, autor e licença).

### Alterações
- **Modelo de IA fora do repositório**: os arquivos do BioCLIP ficam numa Release de pré-lançamento própria (`modelo-bioclip-1`), descrita em `assets/models/bioclip_modelo.json` (tamanho e SHA-256). O build do instalador baixa e confere (`python -m core.model_manager`). O MobileNetV2 continua no repositório só como referência da avaliação e não vai mais para o instalador.
- **IA local só com aves do Brasil**: para fotos com GPS no Brasil, e para fotos sem GPS, a IA local considera só as cerca de 1.750 espécies com registro no país (lista embarcada do iNaturalist), com a confiança renormalizada entre elas. Com 200 fotos do iNaturalist de espécies que o modelo conhece, o acerto na 1ª opção subiu de 48,0% para 59,0% (22 fotos ganhas, nenhuma perdida). Nova opção em **Configurações > Identificação** para desligar o filtro em fotos sem GPS (quem fotografa no exterior).
- **Nuvem sempre consultada quando configurada**: numa amostra de 300 fotos de aves do Brasil, só 29% eram de espécies que a IA local conhece, e nenhum limiar de confiança passou de 60% de acerto. Por isso a IA local não decide mais sozinha: com chave do iNaturalist ou do Google Vision, a espécie é sempre confirmada na nuvem. Sem nuvem, o resultado local aparece como sugestão, com aviso para conferir e as outras candidatas; abaixo de 30% de confiança, é inconclusivo. Sai o aviso "sem registro no Brasil", que o filtro tornou desnecessário.
- **IA local volta a receber a foto inteira esticada para 224x224 px** (sem recorte), em vez da borda cinza (letterbox) adotada na v1.4. Na avaliação com 200 fotos do iNaturalist de 110 espécies que o modelo conhece, esticar acertou a espécie na 1ª opção em 46,0% das fotos, contra 41,5% com borda (top-3: 63,5% contra 59,5%; 15 x 6 fotos discordantes, McNemar p = 0,078). A abertura reduzida e a cópia de 1024 px para a nuvem continuam preservando a proporção original. O relatório da avaliação traz a tabela de limiares dos dois modos e sai em UTF-8 com BOM (acentos certos no PowerShell).

## v1.4

### Novidades
- **Publicar no iNaturalist** (issue #9): botão **Publicar no iNaturalist** cria a observação na conta do usuário com a foto, a espécie, a data de captura e o local. Antes do envio, uma janela de conferência mostra tudo e permite escolher a localização pública (aberta, ocultada ou privada; ocultar é sugerido para espécies CR/EN/VU da Portaria MMA 148/2022 e do Anexo I da CITES), a licença da observação (padrão CC BY) e a descrição; o envio só é liberado depois de o usuário confirmar a conferência. O login é por OAuth com PKCE no navegador (a senha não passa pelo iBirder), e o número da observação é gravado na foto para evitar publicação duplicada. Requer o registro do aplicativo iBirder no iNaturalist.
- **Temas de aparência**: Off-White (o visual de sempre), Clean (fundo branco, fonte Figtree, verde-petróleo nas ações principais) e Clássico (papel creme, títulos com serifa Georgia, verde-musgo). A escolha fica em **Configurações (⚙) > Aparência**, é aplicada na hora, sem reiniciar, e cada tema usa o logo original recolorido. Toda cor da interface passou a vir de tokens (`core/temas.py`).
- **Layout da janela principal** (base): **Configurações (⚙) > Aparência** ganhou a escolha do layout, separada do tema. Há o **Painel completo** (a tela de sempre), o **Fluxo guiado**, a **Ficha compacta** e a **Mesa de trabalho**. Internamente, a janela passou a ser montada a partir de painéis (`ui/layouts/`) e a etapa da identificação fica em `ui/estado_identificacao.py`.
- **Layout Fluxo guiado**: uma etapa por vez (Foto › Identificação › Conferir › Gravar), com a etapa atual em destaque e uma dica do próximo passo. Sem foto aberta, só o quadro da foto aparece; depois, fotos lado a lado, identificação à direita e o restante em abas (Descrição, Classificação e conservação, Local, Sons), sem rolar a janela.
- **Layout Ficha compacta**: tudo numa tela, em três colunas (fotos; identificação, descrição, etimologia, taxonomia e conservação; mapa, dados geográficos e vocalizações), cada uma com rolagem própria, e a barra de ações no rodapé.
- **Layout Mesa de trabalho** (fotos em lote): **Abrir pasta...** (ou **Ctrl+Shift+O**) monta a fila com as fotos JPG e PNG da pasta, com miniaturas e a situação de cada uma (pendente, aberta, gravada, já tinha registro, pulada). A leitura das miniaturas e dos registros do iBirder roda em segundo plano; as fotos já gravadas antes ficam fora da fila. Com **Ir para a próxima ao gravar**, gravar abre a próxima foto pendente, sem o aviso de sucesso a cada foto; **Pular** deixa a foto para depois. A identificação continua uma foto por vez (`core/fila_fotos.py`, `ui/widgets/painel_fila.py`).
- **Busca rápida de espécies**: ao digitar no campo Nome Científico aparecem sugestões do catálogo embarcado (todas as espécies do eBird, as registradas no Brasil primeiro), casando nome científico ou nome em inglês, sem acento e por partes ("turdus rufiv", "great kiskadee"). **Ctrl+K** leva direto ao campo. Ainda não há nome popular em português embarcado: ele continua vindo do WikiAves.
- **Sugestões da IA como botões**: as espécies alternativas aparecem como botões (nome científico e certeza); um clique pesquisa a espécie.
- **Atalhos de teclado**: **Ctrl+O** abre uma foto, **Ctrl+S** grava os dados na fotografia e **Ctrl+K** vai para a busca de espécies (em todos os layouts); **Ctrl+Shift+O** abre uma pasta na fila da Mesa de trabalho.
- **Botão principal destacado**: **Gravar Dados na Fotografia**, **Salvar** e as ações principais dos diálogos usam a cor de destaque do tema; botões desativados ficam visualmente diferentes dos ativos.
- **Aviso de novas versões**: ao abrir, o app consulta a última Release no GitHub (no máximo uma vez a cada 24 h) e, se houver versão nova, mostra as novidades com os botões **Baixar instalador** (link direto do `.exe`), **Ver no GitHub**, **Lembrar depois** e **Ignorar esta versão**, além de um aviso na barra de status. **Ajuda (?) > Verificar atualizações** consulta na hora, e o aviso pode ser desligado nas configurações (⚙). Antes, só aparecia um botão discreto na barra de status, a consulta era feita a cada abertura e as falhas não eram informadas.
- **Instalador**: ao atualizar por cima, apaga a pasta `_internal` da versão anterior antes de copiar a nova (arquivos removidos não ficam para trás), fecha o iBirder se estiver aberto e fixa o `AppId` usado desde a v1.1. Configurações e chaves (`%APPDATA%\iBirder`) são mantidas.

### Correções
- **Nuvem sem "espécies" falsas**: a resposta do Google Vision podia virar "Bird" ou um nome em inglês tratado como nome científico. Agora todo nome devolvido pela nuvem é conferido no catálogo do eBird embarcado: nome em inglês é convertido para o científico e rótulos genéricos ("Bird", "Beak") são descartados. O iNaturalist passa a mostrar o top-3 real, com a certeza de cada sugestão (antes, só a primeira com 99% inventado), e descarta gêneros e organismos que não são aves.
- **Configurações protegidas**: o `config.json` é gravado de forma atômica (uma queda de energia no meio não o deixa pela metade). Se estiver ilegível, o app guarda uma cópia (`config.json.corrompido`) e avisa, em vez de gravar o padrão por cima e apagar as chaves de API. O arquivo editado no Bloco de Notas (UTF-8 com BOM) também é aceito.
- **Instância única**: **Abrir com > iBirder** com o app já aberto envia a foto para a janela existente, em vez de abrir uma segunda janela com outra IA e outro Chrome.
- **IA local**: a inferência passa por uma trava, evitando que a identificação da foto anterior e a da nova usem o mesmo interpretador ao mesmo tempo.
- **Limpeza**: removida a "atualização OTA" do modelo de IA, desativada desde a v1.2 (nunca baixou modelos reais), junto com a restauração de modelo que exigiria administrador em Program Files.
- **Build**: UPX desligado no executável (causa conhecida de falso positivo de antivírus em DLLs do Qt; o instalador já comprime com LZMA2). O CI checa o código com `ruff` e deixou de rodar duas vezes para cada PR. Removidos 73 imports sem uso e 8 `except:` nus.
- **Identificação sem deformar a foto**: antes, a foto inteira era espremida para 224x224 px (numa foto 3:2, a ave ficava achatada em 33% na horizontal). Agora o lado maior vai a 224 px e o restante do quadrado recebe borda cinza neutra, sem recorte. A foto também é aberta já reduzida (no JPEG, a própria decodificação reduz para no mínimo 896 px no lado maior): numa foto de 24 Mpx, cerca de 1,5 Mpx em memória em vez de 24 Mpx e preparo cerca de 2,8 vezes mais rápido no teste. A cópia enviada ao iNaturalist e ao Google Vision passou de 800 para 1024 px no lado maior, também com a proporção original (`modules/step1_identity/preprocessamento.py`).
- Nome comum, etimologia e descrição mostram **"Consultando o WikiAves..."** depois que a espécie é identificada (antes ficava "Aguardando identificação....", como se a IA ainda estivesse trabalhando). Sem descrição no WikiAves, o campo passa a dizer "Descrição não disponível no WikiAves." em vez de ficar à espera.
- Textos de nota e de espera ("Aguardando identificação…") passaram de cinza #9CA3AF para #6B7280: o contraste sobre o fundo branco subiu de 2,5:1 para 4,8:1 (mínimo WCAG AA: 4,5:1).

## v1.3

### Novidades
- **Lista nacional (ICMBio/MMA)**: Portaria MMA nº 148/2022 embarcada (257 aves ameaçadas, incluindo 51 subespécies, e 6 extintas), comparada pelo ID do iNaturalist e pelo nome. Subespécies ameaçadas não marcam a espécie inteira.
- **CITES**: anexos de 1.545 espécies e subespécies de aves (Checklist oficial), com sinônimos e populações não listadas.
- **Outras avaliações (iNaturalist)**: listas estaduais e de outros países no card de conservação, com link; a do estado da foto aparece primeiro.
- **Foto já processada**: o app detecta os dados gravados pelo iBirder, mostra o que foi gravado e quando, e pergunta se deve processar novamente ou ignorar. A gravação passa a incluir `iBirder|Registro|Data` e `iBirder|Registro|Versao`, e regravar substitui o registro anterior.
- **Renomear ao gravar**: no diálogo de gravação, opção de renomear a foto para `NomeComum_aaaammdd` (PascalCase, sem acentos; ex.: `SabiaLaranjeira_20261016.jpg`), com os padrões alternativos com a hora ou com o nome científico, nome editável com prévia e validação, sufixo `_2`, `_3` para nomes existentes, RAW e `.xmp` de mesmo nome renomeados junto. A renomeação acontece depois da gravação: se falhar (arquivo aberto em outro programa), os dados continuam gravados.
- **Nome original preservado**: gravado em `XMP-xmpMM:PreservedFileName` (só na primeira vez), no comentário da foto ("Arquivo original: ...", visível no Explorer), na palavra-chave `iBirder|Arquivo|NomeOriginal` e no `.xmp` do RAW (criado se não existir; o RAW não é alterado). Histórico em `logs/renomeacoes.csv`. O app confere o nome original na foto antes de renomear, e o aviso de foto já processada tem o botão **Desfazer renomeação** (volta também o RAW e o `.xmp`, sem nunca sobrescrever).
- **Aviso de região**: espécie sugerida sem registro no Brasil (lista de 1.759 espécies do iNaturalist) para foto do Brasil aciona a nuvem ou um aviso com os candidatos que ocorrem no país; os candidatos são clicáveis.
- **Instalador menor**: o build exclui QML, bibliotecas Qt não usadas (3D, Charts, Quick Controls...), as DevTools e as traduções do navegador interno, exceto português e inglês (cerca de 150 MB a menos antes da compressão).
- Ferramenta de manutenção `tools/atualizar_listas_conservacao.py`.

### Correções
- **Privacidade**: removidos de `assets/exiftool/` oito arquivos de depuração (`dump_*.txt`, `exif_part*.txt`, `exif_structured_final.md`) com os metadados completos de uma foto do autor (GPS, números de série da câmera e da lente, caminho do usuário no Windows). Não eram usados pelo código e iam para o instalador.

## v1.2

### Novidades
- **WikiAves**: busca interna do próprio site (`getTaxonsJSON.php`), aceitando apenas o resultado com o mesmo nome científico e exigindo esse nome na página. Lista vazia significa "espécie não existe no WikiAves": os buscadores externos não são usados (antes, *Haemorhous cassinii* recebia os dados do guaxe). Validado com 10 espécies no Windows.
- **Etapas em paralelo** (biologia, geografia, taxonomia), com dados do iNaturalist centralizados (de ~9 para 2 requisições por espécie).
- **eBird embarcado**: tabela com 11.167 espécies (código, nome em inglês, ordem, família e link oficial).
- **Player de vocalizações nativo** (QtMultimedia/FFmpeg): toca M4A, MP3 e WAV.
- **Mapa incremental** com Leaflet embarcado e GBIF em segundo plano.
- **Logs** persistentes com rotação, chaves de API mascaradas e **Copiar diagnóstico** no menu de ajuda.
- **Chaves de API** (issue #1): passo a passo reescrito para leigos, incluindo o faturamento exigido pelo Google, links diretos para cada tela e tabela de erros. O botão **Testar Chaves** explica o problema (chave inválida, faturamento, API desativada, chave restrita, token expirado), e o token do iNaturalist pode ser colado como a página o mostra.
- **Build automático** no GitHub Actions: testes, executável, autoteste (`--smoke-test`) e instalador; Release automática em tags `vX.Y`.
- Versão definida em um único lugar (`core/config.py`).

### Correções
- Chaves de API do autor estavam versionadas e eram distribuídas no instalador.
- **Endemismo**: a consulta usava o lugar 6857 do iNaturalist (Reino Unido) e um campo que a API não devolve; toda espécie saía "não endêmica" e isso era gravado nas fotos. Agora usa o Brasil (6878) e mostra endêmica/nativa/introduzida.
- **ICMBio e CITES**: deixam de exibir "Não Avaliado"/"Não Listado" (afirmações falsas) e passam a "Não disponível" enquanto as listas não forem integradas.
- **Gravação na foto**:
  - Darwin Core nunca era gravado (tags inexistentes no ExifTool); agora usa a estrutura `Taxon`.
  - GPS do hemisfério sul/oeste era gravado como norte/leste.
  - Palavras-chave duplicavam a cada gravação.
  - Campos desmarcados no diálogo eram gravados mesmo assim.
  - O autor da foto (`dc:creator`) e o software da câmera eram sobrescritos.
  - Valores desconhecidos viravam dados ("Não endêmico", nome comum "Ave").
  - Valores padrão sobrescreviam dados reais quando uma etapa terminava antes da outra.
- **Teste da chave do Google** mostrava "Sucesso" para chaves inválidas.
- **Vocalizações** em M4A (quase metade das do iNaturalist) não tocavam.
- **Mapa**: arrastar o pino e clicar nos pinos de áudio não tinham efeito.
- **Estabilidade**: resultados de uma foto anterior podiam aparecer na atual; threads em execução eram destruídas (risco de travamento); a interface congelava ao trocar a imagem de referência e ao consultar o GBIF.
- Falha no WikiAves interrompia todas as etapas seguintes; sem GPS, a taxonomia nunca era buscada; com o WikiAves indisponível, os campos ficavam em "Aguardando..." e a gravação ficava bloqueada.
- Fotos verticais eram analisadas deitadas.
- O log de erro era apagado ao fechar o app; o log registrava a chave do Google em texto aberto.
- Em modo desenvolvimento, os biomas não carregavam e o app exigia uma pasta `.venv` (não rodava em conda).
- Documentação corrigida: o modelo é uma **MobileNetV2** (não EfficientNet), reconhece 965 espécies do mundo (cerca de 230 do Brasil), o limiar é 70% e as vocalizações vêm do iNaturalist (não do Xeno-Canto).

## v1.1
- Migração do gerenciador de pacotes para `uv`.
- Caminhos de arquivos empacotados (`APP_DIR`/`sys._MEIPASS`) corrigidos no Windows.
- Ícones *line-art* SVG e padronização visual da interface.
- Identificação em cascata na nuvem (iNaturalist e Google Cloud Vision) e botão para testar as chaves.

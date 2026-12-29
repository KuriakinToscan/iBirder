# iBirder - Guia do UsuÃ¡rio

## Bem-vindo ao iBirder
### EstaÃ§Ã£o ornitolÃ³gica para identificar, contextualizar e catalogar fotografias de aves.

O **iBirder** transforma uma fotografia de ave em um registro organizado. Ele sugere a espÃ©cie, reÃºne informaÃ§Ãµes de bases cientÃ­ficas (WikiAves, iNaturalist, eBird, GBIF, IUCN), mostra o contexto geogrÃ¡fico do registro e grava tudo nos metadados da foto, prontos para o Lightroom, o digiKam ou o Windows Explorer.

A identificaÃ§Ã£o acontece **no seu computador**, com uma rede neural (**BioCLIP**, da Imageomics, treinada com milhÃµes de fotos de seres vivos). As demais informaÃ§Ãµes vÃªm da internet. Quando a IA local fica em dÃºvida, o iBirder pode, **se vocÃª configurar uma chave**, pedir uma segunda opiniÃ£o ao iNaturalist ou ao Google Vision.

> **Saiba o alcance da IA local:** ela considera as cerca de **1.760 aves com registro no Brasil** e, em testes com fotos do iNaturalist, acertou a espÃ©cie na 1Âª opÃ§Ã£o em **cerca de metade** das fotos. Confira sempre com a foto de referÃªncia, as vocalizaÃ§Ãµes e a descriÃ§Ã£o, e use a **nuvem (iNaturalist)**, a **Busca Manual** ou o **Google Lens** quando necessÃ¡rio.

---

## 1. Requisitos

- **Windows 10 ou 11 (64 bits).**
- **Google Chrome instalado:** usado, sem abrir janelas, para consultar o WikiAves.
- **Internet:** necessÃ¡ria para mapas, WikiAves, vocalizaÃ§Ãµes e dados de conservaÃ§Ã£o. A identificaÃ§Ã£o local e a gravaÃ§Ã£o dos metadados funcionam sem internet.

---

## 2. Passo a passo

### [ETAPA 1] Abrir a fotografia
Arraste a foto para a Ã¡rea **Sua foto** ou clique em **Nova identificaÃ§Ã£o**. TambÃ©m Ã© possÃ­vel usar **Abrir com > iBirder** no Windows Explorer.

O iBirder lÃª os metadados da foto: **coordenadas GPS**, **autor** e **data/hora** do registro. Fotos verticais sÃ£o analisadas na orientaÃ§Ã£o correta.

**Foto jÃ¡ processada:** se a foto jÃ¡ tiver dados gravados pelo iBirder, uma janela mostra **o que foi gravado** (espÃ©cie, local, conservaÃ§Ã£o, comentÃ¡rio) e **quando** (data e versÃ£o do iBirder). Escolha **Processar novamente** para refazer a anÃ¡lise ou **Ignorar** para deixar a foto como estÃ¡. Ao gravar de novo, os dados antigos do iBirder sÃ£o substituÃ­dos, sem duplicar.

### [ETAPA 2] IdentificaÃ§Ã£o da espÃ©cie
A IA local analisa a ave e mostra o **nome cientÃ­fico** e a **certeza** dita pela origem: **Confirmada pela nuvem**, **SugestÃ£o a conferir**, **Inconclusiva** ou **SÃ³ atÃ© o nÃ­vel de gÃªnero**, com o percentual ao lado (por exemplo, `SugestÃ£o a conferir 92%`). Pare o mouse sobre ela para ver qual modelo identificou. Se vocÃª roda o iBirder pelo cÃ³digo-fonte, a primeira identificaÃ§Ã£o baixa o modelo (cerca de 90 MB); o instalador jÃ¡ o traz.

Se vocÃª configurou uma chave da nuvem (veja a seÃ§Ã£o 4), o iBirder **sempre** confirma a espÃ©cie na nuvem, porque a certeza da IA local nÃ£o basta para separar acerto de erro. Sem nuvem (ou sem internet), o resultado local aparece como **sugestÃ£o**, com um aviso em amarelo para vocÃª conferir, e as outras candidatas como botÃµes. Se a certeza local ficar abaixo de 30%, a identificaÃ§Ã£o aparece como **inconclusiva**. Nesse caso:

- digite parte do nome cientÃ­fico, do nome popular ("sabiÃ¡", "joao de barro", sem precisar de acento ou hÃ­fen) ou do nome em inglÃªs no campo **Nome cientÃ­fico** (atalho **Ctrl+K**) e escolha uma das sugestÃµes, ou digite o nome completo e pressione Enter. Se o nome popular vale para mais de uma espÃ©cie ("sanhaÃ§o", "periquito"), o Enter sÃ³ abre a lista para vocÃª escolher; ou
- use o botÃ£o **Pesquisar com Google Lens**: a pÃ¡gina do Lens abre no navegador; arraste a foto do iBirder para ela. **Nesse caso, a foto Ã© enviada ao Google.**

Os **candidatos** sugeridos pela IA aparecem como botÃµes, com a certeza de cada um: clique em um deles para buscar as informaÃ§Ãµes dessa espÃ©cie.

**Aves do Brasil ou do mundo:** para fotos com GPS no Brasil, e para fotos sem GPS, a IA local considera sÃ³ as espÃ©cies com registro no paÃ­s (cerca de 1.760, lista do iNaturalist jÃ¡ instalada). Para fotos com GPS no exterior, ela considera as cerca de 11 mil espÃ©cies do mundo. Se vocÃª fotografa no exterior com uma cÃ¢mera sem GPS, desmarque **Fotos sem GPS: considerar sÃ³ aves do Brasil** em **ConfiguraÃ§Ãµes (âš™)**.

**A IA local aprende com as suas fotos:** cada foto gravada com uma espÃ©cie (etapa 7) deixa no seu computador uma "impressÃ£o" da imagem. Nas fotos seguintes, a IA local favorece as espÃ©cies que se parecem com as que vocÃª jÃ¡ confirmou: quem fotografa muito as mesmas aves vÃª a sugestÃ£o certa aparecer mais vezes. SÃ³ a espÃ©cie confirmada entra (gÃªnero, famÃ­lia ou ordem nÃ£o). O efeito Ã© sÃ³ na IA local; com a nuvem configurada, a nuvem continua decidindo.

> Se vocÃª gravar uma espÃ©cie errada, a IA pode repetir o erro em fotos parecidas. Para recomeÃ§ar, use **Zerar memÃ³ria** em **ConfiguraÃ§Ãµes (âš™)**; para desligar, desmarque **Aprender com as fotos que eu gravar**. As fotos nÃ£o mudam.

### [ETAPA 3] LocalizaÃ§Ã£o e mapa
Com GPS na foto, o pino vermelho marca o local no mapa. Sem GPS, aparece o aviso **"Sem dados de localizaÃ§Ã£o, indique manualmente aqui"**: clique nele e pesquise o local pelo nome.

**Arraste o pino** para ajustar o local; os dados geogrÃ¡ficos e as vocalizaÃ§Ãµes sÃ£o recalculados. No canto do mapa, escolha as camadas **Mapa** ou **SatÃ©lite** e ative **Dist. GeogrÃ¡fica (GBIF)** (densidade de registros da espÃ©cie) e **VocalizaÃ§Ãµes** (local das gravaÃ§Ãµes).

O card **Dados geogrÃ¡ficos** mostra paÃ­s, estado e municÃ­pio (OpenStreetMap), o **bioma** (polÃ­gonos do IBGE, calculado no prÃ³prio computador) e se a espÃ©cie Ã© **endÃªmica do Brasil**, nativa ou introduzida (iNaturalist).

### [ETAPA 4] InformaÃ§Ãµes da espÃ©cie
Ao mesmo tempo, o iBirder busca:

- **WikiAves:** nome popular, nome em inglÃªs, etimologia e caracterÃ­sticas. A busca usa o prÃ³prio WikiAves e confere o nome cientÃ­fico; espÃ©cies que nÃ£o existem no WikiAves nÃ£o recebem dados de outra ave.
- **Taxonomia:** classe, ordem, famÃ­lia e gÃªnero (iNaturalist), nome em inglÃªs e link oficial do **eBird** (tabela com 11 mil espÃ©cies, jÃ¡ instalada).
- **Imagem de referÃªncia:** foto da espÃ©cie no iNaturalist, com os crÃ©ditos do autor.

Se o WikiAves estiver indisponÃ­vel, os campos mostram o aviso e as demais informaÃ§Ãµes continuam normalmente.

### [ETAPA 5] VocalizaÃ§Ãµes
O iBirder seleciona **3 gravaÃ§Ãµes do iNaturalist**, priorizando as mais prÃ³ximas do local da foto: mesmo municÃ­pio, mesmo estado, atÃ© 150 km, Brasil e, por fim, outros paÃ­ses. Entre as prÃ³ximas, ficam as mais bem avaliadas.

Clique em uma vocalizaÃ§Ã£o para abrir os detalhes: o player toca gravaÃ§Ãµes **M4A, MP3 e WAV**, e o botÃ£o **Abrir registro** leva Ã  observaÃ§Ã£o original no iNaturalist.

### [ETAPA 6] ConservaÃ§Ã£o
- **IUCN (global):** categoria da Lista Vermelha (via iNaturalist).
- **Brasil (ICMBio/MMA):** lista oficial de espÃ©cies ameaÃ§adas (**Portaria MMA nÂº 148/2022**), jÃ¡ instalada e consultada sem internet. Mostra a categoria (ex.: *VulnerÃ¡vel (VU)*), "NÃ£o ameaÃ§ada" ou, quando sÃ³ uma subespÃ©cie estÃ¡ na lista, qual Ã© ela.
- **CITES:** anexo da convenÃ§Ã£o sobre comÃ©rcio internacional (*Anexo I*, *II* ou *III*), conforme o Checklist oficial da CITES, tambÃ©m jÃ¡ instalado.
- **Outras avaliaÃ§Ãµes (iNaturalist):** listas estaduais brasileiras e de outros paÃ­ses, com link para a fonte. A lista do **estado da foto** aparece primeiro, marcada com â˜….

As listas instaladas sÃ£o atualizadas a cada nova versÃ£o do iBirder.

### [ETAPA 7] Gravar na fotografia
Clique em **Gravar na foto** e escolha os campos que deseja gravar. SÃ³ os campos marcados e com informaÃ§Ã£o conhecida sÃ£o gravados.

O iBirder usa o **ExifTool** e grava:

- **Darwin Core** (`dwc:scientificName`, `dwc:family`, `dwc:order`...), padrÃ£o internacional de dados de biodiversidade;
- **palavras-chave hierÃ¡rquicas** (ex.: *iBirder > Taxonomia > Family > Tyrannidae*), que viram filtros no Lightroom e no digiKam;
- **tÃ­tulo, descriÃ§Ã£o e palavras-chave** visÃ­veis no Windows Explorer;
- **coordenadas GPS**, apenas se a foto ainda nÃ£o tiver GPS prÃ³prio;
- **data da gravaÃ§Ã£o e versÃ£o do iBirder**, usadas para avisar quando a foto for aberta de novo.

**Renomear o arquivo (opcional):** marque **Renomear o arquivo** no mesmo diÃ¡logo. O nome sugerido segue o padrÃ£o **NomeComum_aaaammdd**, com o nome comum sem acentos e cada palavra comeÃ§ando com maiÃºscula, e a data de captura da foto:

- *SabiÃ¡-laranjeira*, foto de 16/10/2026 â†’ `SabiaLaranjeira_20261016.jpg`
- outra foto do mesmo dia â†’ `SabiaLaranjeira_20261016_2.jpg` (o iBirder nunca sobrescreve um arquivo)

TambÃ©m hÃ¡ os padrÃµes com a hora (`NomeComum_aaaammdd_hhmmss`) e com o nome cientÃ­fico (`NomeCientifico_aaaammdd`). O nome pode ser editado antes de gravar, e a prÃ©via mostra o nome final. Se a foto nÃ£o tiver data de captura, complete a data no nome. Arquivos RAW e `.xmp` com o mesmo nome da foto podem ser renomeados junto. O iBirder lembra a sua escolha para as prÃ³ximas fotos.

**O nome original nunca se perde.** Ele fica guardado:

- nos **comentÃ¡rios** da foto ("Arquivo original: IMG_0042.jpg"), visÃ­veis em *Propriedades > Detalhes* no Windows;
- na palavra-chave *iBirder > Arquivo > NomeOriginal*, para buscar a foto pelo nome da cÃ¢mera no Lightroom ou no digiKam;
- no campo padrÃ£o de nome original (*Preserved File Name*) da foto e do `.xmp` do RAW, que o iBirder cria se nÃ£o existir (o arquivo RAW em si nunca Ã© alterado);
- no histÃ³rico `renomeacoes.csv`, na pasta de logs (**Ajuda (?) > Abrir pasta de logs**), que abre no Excel.

Antes de renomear, o iBirder confere se o nome original foi mesmo gravado na foto. Para **voltar ao nome original**, abra a foto no iBirder: o aviso de foto jÃ¡ processada mostra o botÃ£o **Desfazer renomeaÃ§Ã£o**, que tambÃ©m volta o RAW e o `.xmp`.

> **Usa o Lightroom?** Renomeie pelo prÃ³prio Lightroom: um arquivo renomeado fora dele aparece como "ausente" no catÃ¡logo.

> **O arquivo original Ã© alterado.** Mantenha um backup das suas fotos. O iBirder nÃ£o altera o autor da foto nem os dados da cÃ¢mera, e gravar duas vezes a mesma foto nÃ£o duplica as palavras-chave.

### [ETAPA 8] Publicar no iNaturalist (opcional)
Clique em **Publicar no iNaturalist** para criar uma observaÃ§Ã£o na **sua conta** do iNaturalist com a foto, a espÃ©cie, a data de captura e o local.

Antes do envio, uma janela mostra tudo o que serÃ¡ publicado:

- **LocalizaÃ§Ã£o pÃºblica:** *Aberta* mostra a coordenada exata; *Ocultada* mostra um ponto aleatÃ³rio numa Ã¡rea de cerca de 0,2Â° Ã— 0,2Â° (a coordenada real fica guardada e sÃ³ Ã© compartilhada com quem vocÃª autorizar no iNaturalist); *Privada* nÃ£o mostra nenhuma localizaÃ§Ã£o. Para espÃ©cies ameaÃ§adas da lista nacional (CR, EN, VU) ou do Anexo I da CITES, o iBirder **sugere ocultar**.
- **LicenÃ§a da observaÃ§Ã£o:** o padrÃ£o Ã© **CC BY**, que permite o reÃºso dos dados com crÃ©dito e o envio ao GBIF. TambÃ©m hÃ¡ CC BY-NC e CC0.
- **LicenÃ§a da foto:** segue a configuraÃ§Ã£o da sua conta no iNaturalist. Recomendamos **CC BY-NC**.
- **DescriÃ§Ã£o:** texto livre, que pode ser editado.

Marque **"Conferi a espÃ©cie, a data e o local, e a foto Ã© de minha autoria"** para liberar o botÃ£o **Publicar**. A identificaÃ§Ã£o automÃ¡tica pode errar, e a observaÃ§Ã£o fica pÃºblica.

Na primeira publicaÃ§Ã£o, o navegador abre a pÃ¡gina do iNaturalist para vocÃª **autorizar o iBirder**. Sua senha Ã© digitada sÃ³ no site do iNaturalist e nunca passa pelo iBirder. Depois disso, o iBirder lembra a autorizaÃ§Ã£o e sÃ³ pede de novo quando ela expirar.

Ao terminar, o nÃºmero da observaÃ§Ã£o Ã© gravado na foto (*iBirder > Publicacao > iNaturalist*). Se vocÃª tentar publicar a mesma foto de novo, o iBirder avisa, para nÃ£o duplicar a observaÃ§Ã£o.

> A foto precisa ter a **data de captura** (EXIF) e estar em **JPG ou PNG**. Sem localizaÃ§Ã£o, a observaÃ§Ã£o Ã© publicada, mas nÃ£o chega ao grau de pesquisa do iNaturalist.

> **WikiAves:** os Termos de Uso do WikiAves proÃ­bem envio automatizado. A publicaÃ§Ã£o lÃ¡ continua sendo feita por vocÃª, pelo site.

### [ETAPA 9] Publicar no iBirder Stamps (opcional â€” branch `ibirder-stamps`)
O **iBirder Stamps** cria um Ã¡lbum online de figurinhas das suas aves na **sua prÃ³pria conta gratuita da Cloudflare** (sem precisar de cartÃ£o de crÃ©dito, Node.js ou Git).

- **ConfiguraÃ§Ã£o em 3 passos:** em **ConfiguraÃ§Ãµes (âš™) > iBirder Stamps**, crie a conta gratuita na Cloudflare, use o botÃ£o **Gerar chave na Cloudflare** (jÃ¡ preenchido com a permissÃ£o mÃ­nima *Workers Scripts: Edit*), cole a chave, confirme o subdomÃ­nio `*.workers.dev` e escolha o nome e o tÃ­tulo do Ã¡lbum.
- **Capa do Ã¡lbum:** escolha um dos **5 estilos de capa** (*Mosaico de figurinhas*, *Caderno de campo*, *Vitrine fotogrÃ¡fica*, *Capa de colecionador* ou *Galeria limpa*). Cada estilo traz uma ave padrÃ£o, e vocÃª pode substituir por **1 a 3 fotos prÃ³prias** (sempre publicadas sem EXIF/GPS) ou por uma figurinha do Ã¡lbum.
- **Publicar figurinhas:** abra uma foto identificada e clique em **Publicar no iBirder Stamps**. Na janela de conferÃªncia, vocÃª pode escrever uma nota, escolher se a foto vira capa e ajustar a proteÃ§Ã£o de localizaÃ§Ã£o. As imagens sÃ£o convertidas em WebP otimizado (miniatura e HD) e enviadas de forma incremental.
- **ProteÃ§Ã£o inteligente de localizaÃ§Ã£o (OpÃ§Ã£o 1):** para fotos pÃºblicas, o municÃ­pio e o GPS exato sÃ£o mantidos no Ã¡lbum e nas cÃ³pias WebP. Para espÃ©cies ameaÃ§adas (Portaria MMA nÂº 148/2022, Anexo I da CITES ou tÃ¡xon superior com espÃ©cie sensÃ­vel), o iBirder sugere marcar a proteÃ§Ã£o: o municÃ­pio fica oculto, as coordenadas viram um ponto aproximado (~20 km) no mapa e todos os metadados EXIF, GPS e XMP sÃ£o removidos das cÃ³pias WebP.
- **Explorar e Taxonomia:** o Ã¡lbum traz a pÃ¡gina **Explorar Ã¡lbum** (busca por espÃ©cie, famÃ­lia, local ou bioma, modos *Limpo* e *Fotos*, e mapa offline dos 6 biomas do Brasil) e a pÃ¡gina de **Taxonomia** com carimbos para as **45 ordens e 251 famÃ­lias de aves** (com filtro *Somente Brasil* para 32 ordens e 100 famÃ­lias).

Ao publicar, o identificador da figurinha Ã© gravado na foto original (*iBirder > Publicacao > iBirderStamps*) e preservado caso vocÃª regrave os metadados depois.

---

## 3. BotÃµes do topo

- **Recarregar (â†»):** limpa a anÃ¡lise atual.
- **Ajuda (?):** abre um menu com **Manual do usuÃ¡rio**, **Verificar atualizaÃ§Ãµes**, **Copiar diagnÃ³stico** (informaÃ§Ãµes tÃ©cnicas para enviar ao suporte, sem as suas chaves de API) e **Abrir pasta de logs**.
- **ConfiguraÃ§Ãµes (âš™):** aparÃªncia (modo claro ou escuro, paleta de cores e layout), fotos sem GPS (considerar sÃ³ aves do Brasil), chaves de API da identificaÃ§Ã£o em nuvem e o aviso de novas versÃµes.

### Atalhos de teclado

- **Ctrl+O:** abrir uma foto.
- **Ctrl+S:** gravar os dados na fotografia (quando o botÃ£o Gravar estÃ¡ liberado).
- **Ctrl+K:** ir para o campo **Nome cientÃ­fico** e buscar uma espÃ©cie.
- **Ctrl+Shift+O:** abrir uma pasta na fila de fotos (layouts **Trilha**, **Mesa de luz** e **Foco**).
- **Ctrl+Shift+F:** procurar fotos novas numa pasta e nas subpastas (veja **Onde estÃ£o as fotos novas**, abaixo).
- **â†** e **â†’:** foto anterior e seguinte da pasta (layouts **Mesa de luz** e **Foco**).
- No layout **Foco**: **I** abre e fecha a ficha, **F** mostra ou esconde a fila, **+**, **âˆ’** e **0** dÃ£o zoom na foto (ou a roda do mouse), **?** ou **F1** mostra a lista de atalhos e **Esc** fecha o que estiver aberto.
- **Alt+â†’** e **Alt+â†:** avanÃ§ar e voltar uma etapa (layout **Trilha**).
- **Alt+P:** pular a foto e abrir a prÃ³xima pendente da pasta (layout **Trilha**, botÃ£o **Pular** na barra de baixo).

### AparÃªncia

Em **ConfiguraÃ§Ãµes (âš™) > AparÃªncia**, o **Modo** escolhe entre claro e escuro:

- **Igual ao Windows:** o iBirder acompanha o modo do Windows (ConfiguraÃ§Ãµes > PersonalizaÃ§Ã£o > Cores) e muda sozinho, com o programa aberto, quando o Windows muda.
- **Claro** ou **Escuro:** fica sempre assim, qualquer que seja o modo do Windows.

A **Paleta de cores** escolhe as cores, e cada uma tem versÃ£o clara e escura:

- **Off-White:** o visual de sempre, cinza-grafite.
- **Clean:** letras mais leves e verde-petrÃ³leo sÃ³ nos botÃµes principais.
- **ClÃ¡ssico:** papel creme e tÃ­tulos com serifa, como num guia de campo.
- **Gralha-azul:** azul sobre fundo neutro.
- **SabiÃ¡:** ferrugem, a cor do peito do sabiÃ¡-laranjeira, sobre fundo areia.
- **Alto contraste:** preto, branco e amarelo, para quem enxerga pouco.

As bolinhas ao lado de cada paleta mostram o fundo, os quadros e a cor dos botÃµes no modo em uso. No modo escuro, os botÃµes e a legenda do mapa escurecem; o mapa em si continua com as cores de sempre.

No mesmo quadro, **Layout** escolhe a arrumaÃ§Ã£o da tela:

- **Trilha** (padrÃ£o de quem instala a partir da v1.6): um assistente em cinco etapas, **Escolher a foto â€º Identificar â€º Conferir a espÃ©cie â€º Conhecer a ave â€º Gravar e publicar**, com a trilha sempre Ã  vista Ã  esquerda e um botÃ£o principal por tela. Abrir uma foto jÃ¡ leva Ã  identificaÃ§Ã£o, e o resultado jÃ¡ leva Ã  conferÃªncia. **Continuar** avanÃ§a, **Voltar** retorna sem apagar nada, e as etapas jÃ¡ liberadas podem ser abertas direto pela trilha. Na primeira etapa dÃ¡ para abrir uma pasta inteira (veja **Uma pasta em fila**, abaixo). Na etapa Conferir, as espÃ©cies mais provÃ¡veis aparecem com foto de referÃªncia; **Ã‰ esta** confirma e segue.
- **CartÃµes de escolha:** a sua foto ao lado das trÃªs espÃ©cies mais provÃ¡veis, cada uma com uma foto de referÃªncia do iNaturalist (com o nome do autor e a licenÃ§a). Compare a plumagem e o bico e clique em **Ã‰ esta**; se nÃ£o for nenhuma, digite o nome no campo abaixo dos cartÃµes. A ficha da espÃ©cie abre em seguida, com o mapa e os botÃµes de gravar e publicar. **Trocar espÃ©cie** volta aos cartÃµes.
- **Mesa de luz:** para uma pasta inteira, como num editor de fotos: a foto grande no centro, a fila numa tira embaixo e, Ã  direita, a identificaÃ§Ã£o e as seÃ§Ãµes da ficha, que abrem uma por vez. As setas **â†** e **â†’** trocam de foto; **Pular** e **Ir para a prÃ³xima ao gravar** ficam na tira.
- **Foco:** a foto grande no centro, com zoom pela roda do mouse e arrasto, e nada por cima dela. Ã€ direita ficam a identificaÃ§Ã£o e as espÃ©cies candidatas (com **Ã‰ esta**); **Ficha â€º** troca as candidatas pela ficha da espÃ©cie (referÃªncia, sobre, classificaÃ§Ã£o, mapa e sons) e alarga a coluna, sem cobrir a foto. Com uma pasta aberta, a fila aparece Ã  esquerda; em tela pequena ela fica recolhida no botÃ£o **Fila** (tecla **F**). Feito para quem usa o teclado: o botÃ£o **? Atalhos** lista as teclas.
- **Painel completo:** tudo visÃ­vel numa grade de trÃªs colunas, com rolagem.
- **Ficha compacta:** tudo numa tela, em trÃªs colunas (fotos; ficha da espÃ©cie; mapa e sons), cada coluna com rolagem prÃ³pria.

Modo, paleta e layout mudam na hora, enquanto vocÃª escolhe. **AnimaÃ§Ãµes** liga ou desliga o deslizar das gavetas (desligue em computadores lentos ou se o movimento incomodar). **Salvar** mantÃ©m a escolha; **Cancelar** volta ao que estava antes.

> Quem usava o **Fluxo guiado** passa para a **Trilha**, e quem usava a **Mesa de trabalho** passa para a **Mesa de luz** (os dois saÃ­ram na v1.6).

### Uma pasta em fila

1. Nos layouts **Trilha**, **Mesa de luz** ou **Foco**, clique em **Abrir pasta...** no painel **Fila de fotos** (ou **Ctrl+Shift+O**).
2. O iBirder lista as fotos JPG e PNG da pasta (sem subpastas), com miniaturas, e confere quais jÃ¡ tÃªm dados gravados pelo iBirder: essas aparecem como **âœ“ JÃ¡ tinha registro** e ficam fora da fila.
3. A primeira foto pendente abre sozinha. Confira a espÃ©cie e clique em **Gravar na foto** (**Ctrl+S**).
4. Com **Ir para a prÃ³xima ao gravar** marcado, a prÃ³xima foto pendente abre logo depois da gravaÃ§Ã£o, sem o aviso de sucesso a cada foto. A lista mostra cada foto como **âœ“ Gravada**, com a espÃ©cie e o novo nome, se ela foi renomeada.
5. **Pular** deixa a foto para depois. Para voltar a qualquer foto, clique duas vezes nela na lista.

Nas miniaturas (Mesa de luz e Trilha), cada foto mostra o nome do arquivo e, embaixo, a espÃ©cie ou a situaÃ§Ã£o; o selo no canto indica **âœ“** gravada, **â–¶** aberta e **Â»** pulada.

> A identificaÃ§Ã£o continua sendo feita uma foto por vez, a que estÃ¡ aberta: o iBirder nÃ£o consulta o WikiAves em lote.

### Índice de fotos processadas (Ctrl+I)

Clique no botão do **Índice de fotos** no topo da janela (ou pressione **Ctrl+I**) para abrir, em paralelo à janela principal, o controle de todas as fotografias já processadas pelo iBirder.

- **Registro automático:** sempre que você grava os dados numa foto, renomeia ou publica no iNaturalist, o índice é atualizado sozinho e guarda todos os metadados **EXIF e XMP** da imagem no seu computador (`indice_fotos.db`).
- **Links e visualização completa:** clique no nome do arquivo (ou dê duplo clique) para abrir a foto no visualizador padrão; o painel à direita mostra a prévia, os botões **Abrir imagem**, **Mostrar na pasta**, **Abrir no iBirder** e **Re-ler EXIF**, além de todos os campos EXIF e XMP agrupados e pesquisáveis (com botão **Copiar EXIF**).
- **Status do iBirder Stamps:** o índice identifica automaticamente, pelas tags EXIF/XMP da própria foto, se ela já foi publicada no **iBirder Stamps** (mostrando o selo e o filtro dedicado *Publicadas* / *Pendentes*).
- **Varrer pastas:** clique em **Varrer pastas...** para indicar uma ou mais pastas de fotos (com subpastas) e atualizar o índice sem enviar nada para a internet. A varredura é incremental (pula arquivos que não mudaram) e pode ser interrompida a qualquer momento com **Parar**.
- **Fotos movidas ou apagadas:** cada foto gravada pelo iBirder recebe um identificador único (`iBirder|Arquivo|Id`) — e fotos antigas também são reconhecidas pelo hash SHA-256 do arquivo. Se você mover ou renomear uma foto para outra pasta e varrer o destino, o índice atualiza apenas o novo caminho no mesmo registro, sem duplicar. Fotos apagadas ou em HD externo desconectado ficam marcadas como **ausentes** (botão **Verificar arquivos** e **Limpar ausentes**).
- **Exportação:** clique em **Exportar CSV** para salvar a lista filtrada em planilha.

### Novas versões

### Onde estÃ£o as fotos novas

Para um acervo com muitas pastas (viagens, dias, cartÃµes de memÃ³ria), o iBirder mostra em quais subpastas ainda hÃ¡ fotos sem processar.

1. No botÃ£o de ajuda (**?**), escolha **Procurar fotos novas em pastas...** (ou **Ctrl+Shift+F**).
2. Clique em **Escolher pasta...** e indique a pasta principal do acervo. O iBirder olha todas as subpastas e lista, para cada uma, **Fotos novas**, **JÃ¡ processadas** e **Total**. A lista aparece enquanto a busca anda; **Parar** interrompe.
3. Clique no tÃ­tulo de uma coluna para ordenar (por exemplo, as pastas com mais fotos novas primeiro). **Mostrar tambÃ©m as pastas sem fotos novas** inclui as que jÃ¡ estÃ£o em dia.
4. Selecione uma pasta e clique em **Abrir na fila** (ou clique duas vezes) para trabalhÃ¡-la foto por foto (layouts **Trilha**, **Mesa de luz** e **Foco**), ou em **Mostrar no Explorador**.

Conta como processada a foto que tem os dados gravados pelo iBirder (**Gravar na foto**), o mesmo critÃ©rio do **âœ“ JÃ¡ tinha registro** da fila. SÃ³ entram fotos JPG e PNG; pastas ocultas e de sistema (como a Lixeira) ficam de fora, e atalhos de pasta nÃ£o sÃ£o seguidos. Pastas que o Windows nÃ£o deixa ler aparecem listadas no fim, e a busca continua nas outras. Nada Ã© alterado nas fotos.

### Ãndice de fotos processadas (Ctrl+I â€” branch `feat/indice-fotos-processadas`)

> Este recurso estÃ¡ disponÃ­vel na branch `feat/indice-fotos-processadas` (ainda pendente de integraÃ§Ã£o Ã  versÃ£o principal).

Clique no botÃ£o do **Ãndice de fotos** no topo da janela (ou pressione **Ctrl+I**) para abrir, em paralelo Ã  janela principal, o controle de todas as fotografias jÃ¡ processadas pelo iBirder.

- **Registro automÃ¡tico:** sempre que vocÃª grava os dados numa foto, renomeia ou publica no iNaturalist, o Ã­ndice Ã© atualizado sozinho e guarda todos os metadados **EXIF e XMP** da imagem no seu computador (`indice_fotos.db`).
- **Links e visualizaÃ§Ã£o completa:** clique no nome do arquivo (ou dÃª duplo clique) para abrir a foto no visualizador padrÃ£o; o painel Ã  direita mostra a prÃ©via, os botÃµes **Abrir imagem**, **Mostrar na pasta**, **Abrir no iBirder** e **Re-ler EXIF**, alÃ©m de todos os campos EXIF e XMP agrupados e pesquisÃ¡veis (com botÃ£o **Copiar EXIF**).
- **Status do iBirder Stamps:** o Ã­ndice identifica automaticamente, pelas tags EXIF/XMP da prÃ³pria foto, se ela jÃ¡ foi publicada no **iBirder Stamps** (mostrando o selo e o filtro dedicado *Publicadas* / *Pendentes*).
- **Varrer pastas:** clique em **Varrer pastas...** para indicar uma ou mais pastas de fotos (com subpastas) e atualizar o Ã­ndice sem enviar nada para a internet. A varredura Ã© incremental (pula arquivos que nÃ£o mudaram) e pode ser interrompida a qualquer momento com **Parar**.
- **Fotos movidas ou apagadas:** cada foto gravada pelo iBirder recebe um identificador Ãºnico (`iBirder|Arquivo|Id`) â€” e fotos antigas tambÃ©m sÃ£o reconhecidas pelo hash SHA-256 do arquivo. Se vocÃª mover ou renomear uma foto para outra pasta e varrer o destino, o Ã­ndice atualiza apenas o novo caminho no mesmo registro, sem duplicar. Fotos apagadas ou em HD externo desconectado ficam marcadas como **ausentes** (botÃ£o **Verificar arquivos** e **Limpar ausentes**).
- **ExportaÃ§Ã£o:** clique em **Exportar CSV** para salvar a lista filtrada em planilha.


### Novas versÃµes

Ao abrir, o iBirder confere no GitHub, no mÃ¡ximo uma vez por dia, se hÃ¡ versÃ£o nova. Quando hÃ¡, aparece uma janela com as novidades e os botÃµes **Baixar instalador**, **Ver no GitHub**, **Lembrar depois** e **Ignorar esta versÃ£o**, e um aviso fica na barra inferior. Para atualizar, baixe e execute o instalador: suas configuraÃ§Ãµes e chaves de API sÃ£o mantidas.

- Para conferir na hora, use **Ajuda (?) > Verificar atualizaÃ§Ãµes**.
- Para desligar o aviso, desmarque **"Avisar quando houver nova versÃ£o do iBirder"** na engrenagem (âš™).

---

## 4. IdentificaÃ§Ã£o em nuvem (opcional)

Com uma chave configurada, o iBirder confirma toda identificaÃ§Ã£o no **iNaturalist** (recomendado, grÃ¡tis) e, se preciso, no **Google Cloud Vision** (exige conta com faturamento no Google Cloud). VocÃª usa as **suas prÃ³prias chaves**, e sÃ³ uma cÃ³pia reduzida da foto (atÃ© 1024 pixels, sem metadados) Ã© enviada.

Para configurar, clique na **engrenagem (âš™)** e depois em **"Como obter essas chaves? (passo a passo)"**. O botÃ£o **Testar chaves** diz exatamente o que falta quando algo nÃ£o estÃ¡ certo.

> **DICA PRO:** no Brasil, configurar o iNaturalist faz bastante diferenÃ§a, porque a IA local acerta cerca de metade das fotos e a nuvem confirma a espÃ©cie.

---

## 5. Privacidade: o que sai do seu computador

- **A foto:** sÃ³ sai se vocÃª usar a identificaÃ§Ã£o em nuvem (cÃ³pia reduzida, para o serviÃ§o configurado) ou o Google Lens.
- **As coordenadas:** sÃ£o enviadas ao OpenStreetMap (Nominatim) para descobrir paÃ­s, estado e municÃ­pio.
- **O nome da espÃ©cie:** Ã© enviado ao WikiAves, iNaturalist, GBIF e eBird para buscar as informaÃ§Ãµes.
- **MemÃ³ria da IA:** as impressÃµes das fotos gravadas ficam sÃ³ no seu computador (arquivo `memoria_ia.npz` na pasta de dados do iBirder) e nunca sÃ£o enviadas.
- **Chaves de API:** ficam sÃ³ no seu computador e nunca aparecem nos logs nem no diagnÃ³stico.
- **PublicaÃ§Ã£o no iNaturalist:** sÃ³ acontece quando vocÃª clica em **Publicar** e confirma. SÃ£o enviados a foto original (com os metadados), a espÃ©cie, a data, as coordenadas e a descriÃ§Ã£o, para a sua conta. A autorizaÃ§Ã£o fica guardada sÃ³ no seu computador.
- **PublicaÃ§Ã£o no iBirder Stamps (branch `ibirder-stamps`):** sÃ³ acontece quando vocÃª configura o Ã¡lbum ou publica uma figurinha. As imagens otimizadas em WebP e os dados do Ã¡lbum vÃ£o apenas para a **sua prÃ³pria conta da Cloudflare**. Fotos pÃºblicas mantÃªm GPS/EXIF; fotos com proteÃ§Ã£o marcada (sugerido para espÃ©cies ameaÃ§adas ou CITES Anexo I) saem sem municÃ­pio, com coordenadas aproximadas (~20 km) e sem EXIF/GPS/XMP. Fotos de capa personalizadas sempre saem sem EXIF/GPS. A chave da Cloudflare fica sÃ³ no seu `config.json` e Ã© mascarada nos logs.
- **Novas versÃµes:** a consulta ao GitHub informa sÃ³ a versÃ£o do iBirder em uso (como em qualquer acesso Ã  internet, o GitHub recebe o seu endereÃ§o IP). Pode ser desligada na engrenagem (âš™).

---

## 6. SoluÃ§Ã£o de problemas

- **"WikiAves inacessÃ­vel no momento":** verifique se o Google Chrome estÃ¡ instalado e se hÃ¡ internet. As outras informaÃ§Ãµes continuam disponÃ­veis.
- **Aviso "SugestÃ£o da IA local":** confira a espÃ©cie com a foto de referÃªncia e as outras candidatas, ou configure o iNaturalist para a confirmaÃ§Ã£o automÃ¡tica.
- **Ave vagante ou foto do exterior sem GPS:** a IA local sÃ³ sugere aves com registro no Brasil. Use a Busca Manual, ou desmarque a opÃ§Ã£o de fotos sem GPS em ConfiguraÃ§Ãµes (âš™).
- **IdentificaÃ§Ã£o inconclusiva em espÃ©cie comum:** a foto pode estar distante, escura ou com a ave encoberta. Use a Busca Manual ou configure o iNaturalist.
- **VocalizaÃ§Ã£o nÃ£o toca:** a janela mostra o motivo e o botÃ£o **Abrir no navegador**.
- **Erro ao testar as chaves:** siga a mensagem do botÃ£o **Testar chaves** e o passo a passo da engrenagem (âš™).
- **PublicaÃ§Ã£o no iNaturalist:** "porta 8913 ocupada" significa que outro programa usa a porta do retorno da autorizaÃ§Ã£o: feche-o e tente de novo. Se a foto nÃ£o for enviada, a observaÃ§Ã£o jÃ¡ existe: anexe a foto pela pÃ¡gina da observaÃ§Ã£o, sem publicar de novo. Se aparecer "PublicaÃ§Ã£o indisponÃ­vel", esta versÃ£o do iBirder ainda nÃ£o foi registrada no iNaturalist.
- **PublicaÃ§Ã£o no iBirder Stamps (branch `ibirder-stamps`):** se a verificaÃ§Ã£o da chave falhar, gere uma nova pelo botÃ£o **Gerar chave na Cloudflare** com a permissÃ£o *Workers Scripts: Edit* (sem alterar a permissÃ£o). Confira tambÃ©m se o subdomÃ­nio `*.workers.dev` estÃ¡ vÃ¡lido (3 a 63 letras minÃºsculas, nÃºmeros ou hÃ­fen). Para diagnÃ³stico avanÃ§ado pela linha de comando, execute `python tools/testar_stamps.py`.
- **Qualquer outro problema:** use **Ajuda (?) > Copiar diagnÃ³stico** e envie o texto ao suporte.



# iBirder - Guia do Usuário

## Início rápido

O iBirder identifica a espécie da ave na foto, busca os dados em bases científicas, grava essas informações no arquivo e permite montar seu álbum de fotos online.

1. **Abrir foto ou pasta:** arraste para a tela inicial ou clique em **Identificar espécie**.
2. **Conferir a espécie:** compare sua foto com a referência e as outras candidatas.
3. **Conhecer a ave:** veja descrição, taxonomia, conservação, mapa, bioma e cantos.
4. **Gravar e publicar:** salve os dados na foto e, se quiser, envie ao iBirder Stamps.

### Tela inicial

Na tela inicial ficam os quatro atalhos principais:

- **Identificar espécie (Tecla 1):** abre a tela de identificação. Você também pode soltar uma foto direto nesse cartão para começar.
- **Indexar imagens (Ctrl+I):** mostra todas as fotos já processadas, com busca, prévia e filtro por publicação.
- **Publicar imagens (Tecla 3):** abre o assistente do álbum de fotos **iBirder Stamps** na sua conta gratuita da Cloudflare.
- **Ajuda (F1):** abre este guia, além dos botões para checar atualizações, copiar diagnóstico e abrir os logs.

### Requisitos do sistema

- **Sistema:** Windows 10 ou 11 (64 bits).
- **Google Chrome:** usado em segundo plano para consulta de dados da espécie.
- **Internet:** necessária para mapas, WikiAves, vocalizações, listas estaduais e publicação. A identificação local, a gravação dos dados e o índice funcionam offline.

---

## Identificação e layouts

A identificação roda no seu computador com o modelo BioCLIP embarcado (**11.168 espécies do mundo**, cerca de **1.759 com registro no Brasil**). O iBirder lê as informações diretamente no exif da imagem.

### Escolha seu layout em Configurações

Na v2.0, os seis layouts antigos deram lugar a **três opções**. Você troca na hora em **Configurações > Aparência**:

- **Estúdio Fotográfico (Padrão):** foto grande à esquerda, com botão para comparar com a referência. À direita ficam as abas Identificação, Ficha, Local e Sons.
- **Trilha Fluida:** guia a identificação em quatro passos no topo: Foto, Conferir, Conhecer e Gravar. Bom para fazer uma coisa de cada vez.
- **Mesa de Luz Unificada:** três colunas fixas: fila com filtros, comparação lado a lado e ficha com ações à vista. Feito para quem processa muitas fotos.

### Como ler o nível de certeza

O selo de certeza mostra de onde veio o resultado (passe o mouse por cima para ver o nome do modelo):

- **Confirmada pela nuvem:** validada pelo iNaturalist ou Google Vision configurado, com percentual de confiança. Confira a ave na foto de referência e clique em **É esta**.
- **Sugestão a conferir:** resultado apenas da IA local (ou confiança baixa/média na nuvem). Compare com a referência e as outras candidatas (até 3).
- **Só até o nível de gênero / família / ordem:** a foto não permitiu cravar a espécie com segurança. A ficha exibe só os dados que valem para esse nível.
- **Inconclusiva:** confiança local abaixo de 30%. Use a busca manual (**Ctrl+K**), o **Google Lens** ou uma chave de nuvem.

### Busca manual, aves do Brasil e memória local

- **Busca rápida (`Ctrl+K`):** digite parte do nome científico, nome popular (pode ser sem acento ou hífen) ou nome em inglês.
- **Brasil ou mundo:** fotos sem GPS (ou com GPS no Brasil) usam só as aves com registro no país. Se você fotografa fora do Brasil sem GPS, desmarque essa opção em **Configurações > Identificação**.
- **Memória da IA local:** quando você grava uma foto com espécie confirmada, o programa guarda uma referência dela no seu computador para ajudar em fotos parecidas no futuro. Nada vai para a internet. Dá para desligar ou zerar em **Configurações**.
- **Foto já processada:** ao abrir uma foto que já tem dados do iBirder, o app mostra o que foi gravado e pergunta se você quer refazer. Não duplica metadados.

> **Google Lens:** nos casos difíceis, o botão **Google Lens** abre o site no navegador para você arrastar a foto. Nesse caso, a imagem é enviada ao Google.

---

## Ficha, mapa e sons

Com a espécie sugerida ou confirmada, o iBirder busca ao mesmo tempo os dados de campo, conservação, localização e gravações de canto.

- **Descrição e etimologia:** traz nome popular, nome em inglês, características e origem do nome pelo WikiAves. O app confere o nome científico para não misturar espécies.
- **Taxonomia e eBird:** mostra classe, ordem, família e gênero (iNaturalist) e o link da espécie no eBird a partir da tabela já embarcada no programa.
- **Mapa e bioma local:** Marca no mapa onde a foto foi registrada (você pode arrastar o pino), alterna Mapa e Satélite, mostra registros do GBIF e localiza o bioma conforme mapa do IBGE (offline).
- **Vocalizações próximas:** lista até 3 gravações do iNaturalist, dando preferência para o mesmo município, estado e raio de 150 km. Toca direto no app.

### Listas de conservação

- **Brasil (MMA / ICMBio):** tabela offline da **Portaria MMA nº 148/2022**. Subespécies só casam com a subespécie exata.
- **IUCN (global):** categoria da Lista Vermelha puxada do iNaturalist.
- **CITES:** consulta offline aos Anexos I, II e III pelo Checklist oficial.
- **Outras avaliações:** listas estaduais e regionais do iNaturalist, com a do estado da foto em primeiro lugar.

> **Quando para acima de espécie:** se a identificação ficar em gênero, família ou ordem, o iBirder pula WikiAves, IUCN, listas de conservação e sons para não mostrar dados errados. Se só o WikiAves falhar, você pode gravar o resto normalmente.

---

## Gravar e índice de fotos

**Gravar na foto** (`Ctrl+S`) escreve os campos escolhidos no exif da imagem em formato compatível com editores de imagens e no Windows Explorer, sem alterar os dados da câmera nem do autor.

### O que é gravado na imagem

- **Darwin Core:** nome científico, família, ordem, nível taxonômico e qualificador de identificação.
- **Palavras-chave em árvore:** por exemplo, `iBirder > Taxonomia > Family > Corvidae`, para filtrar rápido em catálogos.
- **Título, descrição e palavras-chave do Windows:** aparecem em *Propriedades > Detalhes*.
- **Coordenadas GPS:** só são gravadas se a foto já não tiver em seu exif. Neste caso a localização é aproximada conforme informada pelo usuário.
- **Identificador único da foto:** ao gravar, o iBirder gera e preserva um código único na imagem (`iBirder > Arquivo > Id`). É ele que permite ao Índice de fotos reconhecer o arquivo mesmo quando você move ou renomeia a foto para outra pasta, sem duplicar registros.

### Renomear arquivo (opcional)

Você pode renomear ao gravar no formato `NomeComum_aaaammdd` (exemplo: `GralhaAzul_20261229.jpg`), com hora ou nome científico. Se já existir um arquivo com o mesmo nome, o app adiciona um número no final e nunca sobrescreve. O nome original fica salvo nos metadados, numa palavra-chave própria, no campo de nome preservado (e no `.xmp` dos RAWs) e no arquivo `renomeacoes.csv` na pasta de logs.

### Índice de fotos processadas (Ctrl+I)

Abra por **Indexar imagens** na tela inicial ou com `Ctrl+I`. Ele mantém um banco local (`indice_fotos.db`) atualizado sozinho toda vez que você grava ou publica uma foto.

- **Busca e prévia:** filtre por espécie, local, status ou qualquer campo gravado. Dá para ver a miniatura, abrir a foto no visualizador padrão ou jogar de volta no iBirder.
- **Varrer pastas e rastrear movidas:** lê subpastas offline e pula arquivos que não mudaram. Se você mover uma foto de pasta, o identificador único atualiza o caminho sem duplicar.
- **Status no iBirder Stamps:** mostra quais fotos já foram publicadas no álbum online e quais ainda faltam.
- **Limpeza e exportação:** use **Verificar arquivos**, **Limpar ausentes** (fotos apagadas ou em HD externo) e **Exportar CSV**.

---

## iBirder Stamps

Monte um álbum de fotos online das suas aves para exibir ou compartilhar com seus amigos.

### Configuração em três passos

1. Em **Configurações > iBirder Stamps**, crie a conta gratuita na Cloudflare e clique em **Gerar chave na Cloudflare** (a permissão necessária já vem marcada).
2. Cole a chave, clique em **Testar conexão** e escolha seu subdomínio `*.workers.dev`, o nome e o título do álbum.
3. Escolha um dos **5 estilos de capa** (*Mosaico de fotos*, *Caderno de campo*, *Vitrine fotográfica*, *Capa de colecionador* ou *Galeria limpa*), use a imagem padrão ou até 3 fotos suas e clique em **Criar álbum no servidor**.

### O que tem no álbum publicado

- **Explorar e mapa de biomas:** busca por espécie, família, local ou bioma, modos Limpo e Fotos e mapa offline dos 6 biomas terrestres brasileiros.
- **Taxonomia por ordem e família:** página separada com as **45 ordens e 251 famílias de aves** e filtro *Somente Brasil* (32 ordens e 100 famílias).

### Localização de espécies ameaçadas

> **Privacidade para espécies sensíveis:** em aves comuns, município e GPS exato são mantidos. Em espécies ameaçadas (Portaria MMA nº 148/2022) ou no Anexo I da CITES, o programa sugere ocultar o local: o município sai, o mapa usa ponto aproximado (~20 km) e os metadados são apagados das cópias WebP. Fotos de capa próprias sempre vão sem GPS nem metadados.

> **Publicação no iNaturalist:** o botão está escondido por enquanto na v2.0, aguardando o registro oficial do app no iNaturalist. Quando sair, volta ao lado do **Publicar iBirder Stamps**.

---

## Nuvem (chaves)

A IA local já cobre 11.168 espécies (~1.759 no Brasil), mas uma chave gratuita do **iNaturalist** ajuda bastante nas fotos mais difíceis. Só uma cópia reduzida (até 1024 px, sem metadados) é enviada.

- **iNaturalist (recomendado):** grátis, não pede cartão, especialista em biodiversidade, token válido por cerca de 24 horas (pode renovar).
- **Google Cloud Vision:** cota gratuita até 1.000 consultas/mês, exige cartão para ativar, identificação genérica (serve como reforço), chave não expira.

### 1. Token do iNaturalist (2 minutos)

1. Entre na sua conta em [inaturalist.org](https://www.inaturalist.org).
2. Depois do login, abra [inaturalist.org/users/api_token](https://www.inaturalist.org/users/api_token).
3. Selecione todo o texto (`Ctrl+A`) e copie (`Ctrl+C`). O iBirder pega só o código automaticamente.
4. Em **Configurações > Integrações em nuvem**, cole em **Token iNaturalist**, clique em **Testar chaves** e salve.

### 2. Chave do Google Cloud Vision (opcional)

1. Crie o projeto `iBirder` em [console.cloud.google.com/projectcreate](https://console.cloud.google.com/projectcreate).
2. Vincule uma conta de faturamento em [console.cloud.google.com/billing](https://console.cloud.google.com/billing). Vale criar um alerta de gastos baixo (por exemplo, R$ 5).
3. Ative a **Cloud Vision API** em [console.cloud.google.com/apis/library/vision.googleapis.com](https://console.cloud.google.com/apis/library/vision.googleapis.com).
4. Em **Credenciais**, crie uma **Chave de API** e restrinja o uso só à Cloud Vision API.
5. Cole a chave em **Configurações > Integrações em nuvem**, clique em **Testar chaves** e salve.

---

## Atalhos de teclado

- **`1` `2` `3` `4`** — Abrir Identificar, Índice, Publicar ou Ajuda (Tela inicial)
- **`F1`** — Abrir Guia do usuário (Todo o app)
- **`Ctrl+O`** — Abrir uma fotografia (Identificação)
- **`Ctrl+Shift+O`** — Abrir uma pasta na fila de fotos (Identificação)
- **`Ctrl+K`** — Busca rápida de espécie por nome (Identificação)
- **`Ctrl+S`** — Gravar dados na fotografia atual (Identificação)
- **`Ctrl+I`** — Abrir Índice de fotos processadas (Todo o app)
- **`Alt+P`** — Pular foto e ir para a próxima da fila (Identificação com fila)
- **`/`** — Ir para o campo de busca neste guia (Guia do usuário)
- **`Esc`** — Fechar busca, modal, prévia ou aviso (Todo o app)

---

## Privacidade e problemas

Suas chaves e a memória da IA ficam só no seu computador e não entram no diagnóstico copiado.

### O que sai do seu computador

- **Foto reduzida:** só se você configurar iNaturalist ou Google Vision (cópia até 1024 px, sem metadados).
- **Coordenadas GPS:** OpenStreetMap (Nominatim) para descobrir país, estado e município.
- **Nome da espécie:** WikiAves, iNaturalist, GBIF e eBird para buscar ficha, mapa e cantos.
- **Memória da IA e índice:** ficam só no seu disco (`memoria_ia.npz` e `indice_fotos.db`).
- **Álbum iBirder Stamps:** vai apenas para a sua conta Cloudflare quando você clica em publicar.
- **Chaves de acesso:** salvas no `config.json` local e escondidas nos logs.

### Problemas comuns

- **WikiAves fora do ar:** confira se o Google Chrome está instalado e se a internet está funcionando. O resto dos dados continua normal.
- **Ave de fora do Brasil sem GPS:** desmarque *Fotos sem GPS: considerar só aves do Brasil* em **Configurações > Identificação** ou use `Ctrl+K`.
- **Token do iNaturalist expirado:** o token dura cerca de 24 horas; basta gerar outro seguindo a seção *Nuvem (chaves)*.
- **Erro ao conectar na Cloudflare:** gere uma chave nova pelo botão **Gerar chave na Cloudflare** sem mudar a permissão já marcada.
- **Qualquer outro problema:** clique em **Copiar diagnóstico** no rodapé e mande o texto para análise (suas chaves não vão junto).

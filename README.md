<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/marca/ibirder_lockup_horizontal_sem_slogan_escuro.svg">
  <img alt="iBirder" src="assets/marca/ibirder_lockup_horizontal_sem_slogan_claro.svg" width="320">
</picture>

**Identifique e organize suas fotos de aves.** IA local a serviço da ciência cidadã.

## 📖 Sobre o Projeto
O **iBirder** é uma ferramenta de código aberto para observadores de aves, ornitólogos e fotógrafos de natureza. Ele sugere a espécie a partir de uma foto, reúne informações de bases científicas, mostra o contexto geográfico do registro e grava tudo nos metadados da imagem.

A identificação roda **no seu computador**. Quando a IA local fica em dúvida, o app pode consultar o iNaturalist ou o Google Vision, usando as **suas** chaves de API.

## ✨ Principais Recursos
- **Identificação em cascata**: IA local primeiro (sem custo e sem internet), só com aves do Brasil para fotos daqui. Com chaves configuradas, a espécie é sempre confirmada no iNaturalist e, se preciso, no Google Cloud Vision; sem elas, o resultado local é uma sugestão para conferir.
- **Privacidade (BYOK)**: a foto só sai do computador na consulta à nuvem (cópia reduzida) ou no Google Lens, por ação do usuário.
- **Integração com o WikiAves**: nome popular, etimologia e características das espécies brasileiras.
- **Contexto geográfico**: município, estado, bioma (IBGE), endemismo no Brasil, mapa de ocorrência (GBIF) e vocalizações próximas ao local da foto.
- **Conservação**: IUCN, lista nacional (Portaria MMA 148/2022), CITES e avaliações estaduais e de outros países (iNaturalist).
- **Metadados científicos**: Darwin Core, palavras-chave hierárquicas (Lightroom/digiKam) e campos do Windows, com escolha dos campos a gravar.
- **iBirder Stamps** *(em desenvolvimento na branch `ibirder-stamps`)*: álbum online de figurinhas na sua própria conta gratuita da Cloudflare (Workers Static Assets), com 5 estilos de capa, página *Explorar álbum*, mapa offline de biomas, página de *Taxonomia* (45 ordens e 251 famílias) e proteção inteligente de GPS (Opção 1).

## 🌟 Novidades na v1.6
- **Modo claro e escuro**, igual ao Windows por padrão, e seis **paletas de cores** (Off-White, Clean, Clássico, Gralha-azul, Sabiá e Alto contraste).
- **Cinco layouts novos**: **Trilha** (assistente em cinco etapas, padrão de instalação nova), **Cartões de escolha** (as três espécies mais prováveis com foto de referência), **Mesa de luz** (pasta inteira, como num editor de fotos) e **Foco** (a foto na janela toda, com zoom e atalhos). Continuam o **Painel completo** e a **Ficha compacta**; o Fluxo guiado e a Mesa de trabalho deram lugar à Trilha e à Mesa de luz.

## 🌟 Novidades na v1.4
- **Temas de aparência**: Off-White (o visual de sempre), Clean e Clássico, escolhidos em **Configurações (⚙) > Aparência** e aplicados na hora, sem reiniciar.
- **Quatro layouts da janela**: **Painel completo**, **Fluxo guiado** (uma etapa por vez), **Ficha compacta** (tudo numa tela) e **Mesa de trabalho**, com a fila das fotos de uma pasta e a opção de ir para a próxima foto ao gravar. A identificação continua uma foto por vez.
- **Busca rápida de espécies (Ctrl+K)**: sugestões do catálogo embarcado do eBird enquanto você digita, com as aves registradas no Brasil primeiro. As sugestões da IA viram botões clicáveis.
- **Atalhos**: **Ctrl+O** abre uma foto, **Ctrl+S** grava os dados e **Ctrl+Shift+O** abre uma pasta na Mesa de trabalho.
- **Foto aberta já reduzida**: menos memória e preparo mais rápido na identificação, e cópia de 1024 px com a proporção original para a nuvem.
- **Aviso de novas versões**: o app avisa quando sai uma versão nova, com link direto para o instalador.
- **Publicar no iNaturalist** (pronto, ainda inativo): o código para enviar a observação com a foto já está no app, mas só funciona depois que o aplicativo iBirder for registrado no iNaturalist ([issue #13](https://github.com/KuriakinToscan/iBirder/issues/13)).

## 🌟 Novidades na v1.3
- **Conservação completa**: lista nacional oficial (**Portaria MMA nº 148/2022**, ICMBio) e anexos da **CITES** embarcados, consultados sem internet. Novas **outras avaliações** do iNaturalist: listas estaduais (a do estado da foto em destaque) e de outros países.
- **Foto já processada**: ao abrir uma foto que já tem dados do iBirder, o app mostra o que foi gravado e quando, e pergunta se deve processar novamente ou ignorar.
- **Renomear ao gravar**: opção de renomear a foto no padrão `NomeComum_aaaammdd` (ex.: `SabiaLaranjeira_20261016.jpg`), com sufixo automático para fotos em sequência, RAW/.xmp renomeados junto, nome original guardado nos metadados (comentário, palavra-chave e `.xmp` do RAW) e no histórico `renomeacoes.csv`, e botão para desfazer.
- **Aviso de região**: se a IA local sugerir uma espécie sem registro no Brasil para uma foto do Brasil, o app consulta a nuvem ou avisa e mostra os candidatos que ocorrem no país (clicáveis).
- **Instalador menor**: partes do Qt que o app não usa (QML, 3D, gráficos, traduções do navegador interno) ficam de fora.

## 🌟 Novidades na v1.2
- **WikiAves mais rápido e preciso**: busca interna do próprio WikiAves, com validação do nome científico. Aves que não existem no WikiAves não recebem mais dados de outra espécie.
- **Etapas em paralelo**: biologia, geografia e taxonomia rodam ao mesmo tempo; uma falha no WikiAves não interrompe as demais etapas nem bloqueia a gravação.
- **Vocalizações**: novo player nativo que toca M4A, MP3 e WAV (antes, gravações M4A, quase metade das do iNaturalist, não tocavam).
- **Dados corrigidos**: endemismo no Brasil passa a vir do iNaturalist (antes, toda espécie saía "não endêmica"); ICMBio e CITES aparecem como "Não disponível" em vez de valores enganosos.
- **Metadados corrigidos**: Darwin Core gravado de fato; GPS no hemisfério correto; palavras-chave sem duplicação; os campos desmarcados no diálogo não são mais gravados; o autor da foto e os dados da câmera não são mais sobrescritos.
- **Mapa incremental**: carregado uma única vez, GBIF em segundo plano; arrastar o pino e clicar nos áudios voltaram a funcionar.
- **eBird embarcado**: link oficial, código e nome em inglês de 11 mil espécies sem internet.
- **Chaves de API**: novo passo a passo para leigos (inclui o faturamento exigido pelo Google) e botão **Testar chaves** que explica o erro; antes, uma chave inválida do Google aparecia como válida.
- **Estabilidade**: resultados de uma foto anterior não se misturam com a atual; logs com rotação, chaves mascaradas e **Copiar diagnóstico** no menu de ajuda.
- **Segurança**: chaves de API não são mais distribuídas no instalador.
- **Build automático**: testes, autoteste do executável e instalador gerados pelo GitHub Actions.

## ⚠️ Limitações conhecidas
- A IA local considera as cerca de **1.760 aves com registro no Brasil** (e, para fotos com GPS no exterior, ~11 mil espécies do mundo). Numa amostra de 300 fotos do iNaturalist no Brasil, ela acertou a espécie na 1ª opção em **47%** das fotos: confira sempre, e use a nuvem (iNaturalist), a Busca Manual ou o Google Lens quando necessário.
- As listas embarcadas (MMA, CITES, ocorrência no Brasil) refletem a data da versão; são atualizadas com `tools/atualizar_listas_conservacao.py`.
- O token do iNaturalist expira em cerca de 24 horas.

## 🗺️ Em desenvolvimento
- **Documentação técnica e memória portável**: veja [SPEC.md](SPEC.md) (arquitetura, contratos de dados e mapa oficial de branches) e [docs/memoria_desenvolvimento.md](docs/memoria_desenvolvimento.md).
- **iBirder Stamps** *(branch `ibirder-stamps`, `4f378da0`)*: álbum estático online de figurinhas na Cloudflare (Workers Static Assets Direct Upload, 5 capas + 1–3 fotos próprias, Página 2 *Explorar álbum*, mapa vetorial dos 6 biomas, GPS Opção 1 e página de *Taxonomia* com 45 ordens e 251 famílias).
- **Índice de fotos processadas** *(branch `feat/indice-fotos-processadas`, `8e81d7e0`)*: banco SQLite local (`indice_fotos.db`, **Ctrl+I**), leitura completa de EXIF/XMP via Pillow, varredura incremental de pastas, rastreamento de fotos movidas (`iBirder|Arquivo|Id|<uuid4>` + SHA-256) e detecção de publicação no iBirder Stamps.
- **Frentes menores em branches remotas** *(pendentes de merge na `main`)*:
  - `origin/claude/project-thread-diiepg` (`2c2c28b`): miniaturas de volta na Trilha, botão **Pular** (**Alt+P**) e carregamento mais leve para pastas grandes.
  - `origin/claude/project-thread-jqqr52` (`2afb824`): varredor de fotos novas em subpastas (**Ctrl+Shift+F**).
  - `origin/claude/project-thread-mste4l` (`9e94759`): tela de Boas-vindas da marca no instalador em 7 escalas DPI.
  - `origin/claude/project-thread-eh6rao` (`3ef8bd9`): superada por `q32nt0` (já na `main`); não mesclar.
- **Publicar o registro** ([issue #9](https://github.com/KuriakinToscan/iBirder/issues/9)):
  - iNaturalist: envio direto da observação com a foto, depois da conferência do usuário. Licença padrão da observação: CC BY. A localização das espécies ameaçadas é ocultada por sugestão. O código está pronto; falta registrar o aplicativo no iNaturalist para ativar.
  - WikiAves (planejado): assistente que prepara os dados e abre a página de envio. O envio é manual, porque os Termos de Uso do WikiAves proíbem automação.

## 🛠️ Tecnologias e Fontes
- **IA local**: **BioCLIP** (Imageomics, ViT-B/16 treinado com o TreeOfLife-10M), usado sem treino adicional (zero-shot) e convertido para **LiteRT** (TensorFlow Lite) com pesos INT8 (88 MB).
- **Interface**: **Python 3.12** e **PySide6** (Qt 6).
- **Mapas e geografia**: **Leaflet** (embarcado), **OpenStreetMap**, **Nominatim** e polígonos de biomas do **IBGE**.
- **Fontes de dados**:
  - **WikiAves**: nome popular, etimologia e características.
  - **iNaturalist**: taxonomia, imagem de referência, vocalizações, status IUCN, avaliações regionais e endemismo no Brasil.
  - **MMA/ICMBio**: Portaria MMA nº 148/2022 (lista oficial embarcada).
  - **CITES**: Checklist oficial (Species+), embarcado.
  - **eBird / Clements (Cornell Lab)**: códigos, nomes em inglês e links oficiais (tabela embarcada).
  - **GBIF**: mapas de densidade de ocorrência.
- **Metadados**: **ExifTool** (Phil Harvey).
- **Álbum online (branch `ibirder-stamps`)**: **Cloudflare Workers Static Assets** (Direct Upload REST API, plano gratuito) e ilustrações de famílias **huashu-bird-sticker** (CC BY 4.0).

## 🚀 Instalação e Uso

### Para usuários (Windows 10/11, 64 bits)
1. Instale o **Google Chrome**, se ainda não tiver (usado para consultar o WikiAves).
2. Baixe o instalador mais recente em [Releases](https://github.com/KuriakinToscan/iBirder/releases) e execute `Instalador_iBirder_v1.6.exe`.
3. Abra uma foto arrastando-a para a janela, pelo botão **Nova identificação** ou por **Abrir com > iBirder** no Windows Explorer.
4. (Opcional) Configure a identificação em nuvem na **engrenagem (⚙)**. O passo a passo está em [manual_apis_nuvem.md](manual_apis_nuvem.md).

O guia completo está no app (botão **?** > **Manual do usuário**) e em [guia_do_usuario.md](guia_do_usuario.md).

### Para desenvolvedores
Com `uv` (recomendado):
1. Clone o repositório.
2. `uv venv` e ative com `.\.venv\Scripts\Activate.ps1` (PowerShell).
3. `uv pip install -r requirements.txt`
4. `python main.py`

Também funciona em ambientes **conda** ou **venv**: basta `pip install -r requirements.txt` no ambiente ativo.

- **Testes**: `pip install pytest` e `python -m pytest tests`. Os testes não acessam a rede; os do mapa com QtWebEngine rodam com `IBIRDER_TESTES_GUI=1`.
- **Autoteste do app**: `python main.py --smoke-test` abre o app e verifica modelo, ExifTool, biomas, eBird, listas de conservação, áudio e mapa.
- **Teste real do WikiAves**: `python tools/testar_wikiaves.py` (o WikiAves bloqueia servidores; rode no seu computador).
- **Teste real do iBirder Stamps (branch `ibirder-stamps`)**: `python tools/testar_stamps.py` (somente leitura; `--publicar` testa envio temporário e privacidade GPS na Cloudflare).
- **Catálogo de famílias do Stamps**: `python tools/gerar_catalogo_familias.py` regenera `assets/stamps_familias/`.
- **Listas de conservação**: `python tools/atualizar_listas_conservacao.py [mma|cites|brasil]` regenera `assets/conservacao/` (exige internet e o `pdftotext`).
- **Build local**: `build.ps1` (PyInstaller + Inno Setup 6, se instalado).
- **Chaves de API**: ficam no `config.json` local, ignorado pelo Git. Use `config.example.json` como modelo.
- **Especificação e memória técnica**: consulte [SPEC.md](SPEC.md) e [docs/memoria_desenvolvimento.md](docs/memoria_desenvolvimento.md).

### Publicar uma versão
1. Atualize `APP_VERSION` em `core/config.py` (única fonte da versão).
2. Integre na `main` e crie a tag: `git tag v1.6` e `git push origin v1.6`.
3. O GitHub Actions testa, gera o instalador e cria a Release automaticamente. A tag precisa ser igual a `v` + `APP_VERSION`.

## ⚖️ Licença
Este software é distribuído sob a licença **GNU GPL v3**. O nome, o logo e o ícone do iBirder (`assets/marca/`, guia em `docs/marca.md`) não fazem parte da GPL: todos os direitos reservados, com uso livre para se referir ao projeto (ver `assets/marca/LICENCA.md`). Componentes de terceiros: ExifTool (Artistic/GPL), Leaflet (BSD-2), PySide6/Qt (LGPL), modelo BioCLIP da Imageomics (MIT; aviso em `assets/models/LICENCA_BIOCLIP.txt`), ilustrações de famílias do iBirder Stamps em `assets/stamps_familias/` (`alchaincyf/huashu-bird-sticker`, **CC BY 4.0**; exceção `Mohoidae.svg` em CC0/GPL v3 — ver `assets/stamps_familias/LICENCA.md`) e, só na ferramenta de avaliação, modelo Birds V1 do Google (Apache 2.0).

---
*Desenvolvido por Kuriakin Toscan | 2026*

#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#
#  Este programa é um software livre: você pode redistribuí-lo e/ou
#  modificá-lo sob os termos da Licença Pública Geral GNU conforme
#  publicada pela Free Software Foundation, tanto a versão 3 da
#  Licença, como (a seu critério) qualquer versão posterior.
#
#  Este programa é distribuído na esperança de que possa ser útil,
#  mas SEM NENHUMA GARANTIA; sem uma garantia implícita de
#  ADEQUAÇÃO A QUALQUER MERCADO OU APLICAÇÃO EM PARTICULAR.
#  Veja a Licença Pública Geral GNU para mais detalhes.
#
#  Você deve ter recebido uma cópia da Licença Pública Geral GNU
#  junto com este programa. Se não, veja <https://www.gnu.org/licenses/>.

"""Painel reutilizável para conectar a conta da Cloudflare e criar o álbum iBirder Stamps."""

from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.paths import APP_DIR
from core.style_manager import StyleManager
from modules.step8_stamps import cloudflare_client as cf
from modules.step8_stamps import stamps_album
from modules.step8_stamps.stamps_worker import ProvisionarStampsWorker, VerificarContaStampsWorker


class PainelContaStamps(QWidget):
    """
    Guia de três passos para autorizar o iBirder na conta gratuita da Cloudflare
    (Workers Static Assets), escolher estilo/fotos de capa e criar ou atualizar o álbum online.
    """

    conta_configurada = Signal(dict)

    def __init__(self, parent=None, destaque_primario=False):
        super().__init__(parent)
        self._account_id = ""
        self._account_name = ""
        self._worker_verificar = None
        self._worker_provisionar = None
        self._capa_acao = ""
        self._capa_caminho = ""
        self._capa_caminhos = []
        self._capa_figurinha_id = ""
        self._capa_salva = {"foto_origem": "automatica"}
        self._montar_ui(destaque_primario)

    def _montar_ui(self, destaque_primario):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Passo 1: conta gratuita e Template URL da chave
        lbl_passo1 = QLabel("1. Criar conta e chave")
        lbl_passo1.setProperty("class", "lbl-titulo-sessao")
        layout.addWidget(lbl_passo1)

        lbl_explicacao = QLabel(
            "O iBirder Stamps hospeda seu álbum de figurinhas na sua própria conta gratuita "
            "da Cloudflare (sem cartão de crédito, até 20.000 arquivos e tráfego ilimitado). "
            "Crie a conta e gere uma chave com permissão apenas para publicar o álbum."
        )
        lbl_explicacao.setWordWrap(True)
        StyleManager.estilizar(lbl_explicacao, "color: var(--texto_secundario); font-size: 12px;")
        layout.addWidget(lbl_explicacao)

        linha_links = QHBoxLayout()
        linha_links.setSpacing(8)
        self.btn_criar_conta = QPushButton("Criar conta na Cloudflare")
        self.btn_criar_conta.setCursor(Qt.PointingHandCursor)
        self.btn_criar_conta.setToolTip("Abre a página gratuita de cadastro da Cloudflare no navegador.")
        self.btn_criar_conta.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(cf.URL_CADASTRO_CLOUDFLARE))
        )

        self.btn_gerar_chave = QPushButton("Gerar chave na Cloudflare")
        self.btn_gerar_chave.setCursor(Qt.PointingHandCursor)
        self.btn_gerar_chave.setToolTip(
            "Abre a página de chaves da Cloudflare já preenchida com a permissão mínima necessária."
        )
        self.btn_gerar_chave.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(cf.url_criar_token()))
        )

        linha_links.addWidget(self.btn_criar_conta)
        linha_links.addWidget(self.btn_gerar_chave)
        linha_links.addStretch()
        layout.addLayout(linha_links)

        # Passo 2: colar a chave e testar conexão
        lbl_passo2 = QLabel("2. Conectar sua conta")
        lbl_passo2.setProperty("class", "lbl-titulo-sessao")
        layout.addWidget(lbl_passo2)

        linha_token = QHBoxLayout()
        linha_token.setSpacing(8)
        self.input_token = QLineEdit()
        self.input_token.setPlaceholderText("Cole sua chave da Cloudflare aqui")
        self.input_token.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        self.input_token.textChanged.connect(self._atualizar_botao_acao)
        linha_token.addWidget(self.input_token, 1)

        self.btn_testar = QPushButton("Testar conexão")
        self.btn_testar.setCursor(Qt.PointingHandCursor)
        self.btn_testar.setToolTip("Valida a chave e descobre automaticamente sua conta e subdomínio.")
        self.btn_testar.clicked.connect(self._testar_conexao)
        linha_token.addWidget(self.btn_testar)

        form_conta = QFormLayout()
        form_conta.setLabelAlignment(Qt.AlignRight)
        form_conta.setVerticalSpacing(6)
        form_conta.addRow(QLabel("Chave da Cloudflare:"), linha_token)

        self.lbl_conta = QLabel("Conta ainda não verificada.")
        self.lbl_conta.setWordWrap(True)
        StyleManager.estilizar(self.lbl_conta, "color: var(--texto_secundario); font-size: 12px;")
        form_conta.addRow("", self.lbl_conta)
        layout.addLayout(form_conta)

        # Passo 3: endereço, capa e preferências do álbum
        lbl_passo3 = QLabel("3. Endereço, capa e opções do álbum")
        lbl_passo3.setProperty("class", "lbl-titulo-sessao")
        layout.addWidget(lbl_passo3)

        form_album = QFormLayout()
        form_album.setLabelAlignment(Qt.AlignRight)
        form_album.setVerticalSpacing(6)

        self.input_subdominio = QLineEdit()
        self.input_subdominio.setPlaceholderText("ex.: aves-joao")
        self.input_subdominio.textChanged.connect(self._atualizar_previa_url)
        form_album.addRow(QLabel("Subdomínio:"), self.input_subdominio)

        self.input_nome_album = QLineEdit("ibirder-stamps")
        self.input_nome_album.setPlaceholderText("ex.: ibirder-stamps")
        self.input_nome_album.textChanged.connect(self._atualizar_previa_url)
        form_album.addRow(QLabel("Nome do álbum:"), self.input_nome_album)

        self.input_titulo_album = QLineEdit("Meu álbum de aves")
        self.input_titulo_album.setPlaceholderText("Título exibido no topo do álbum")
        form_album.addRow(QLabel("Título do álbum:"), self.input_titulo_album)

        self.input_autor = QLineEdit()
        self.input_autor.setPlaceholderText("Seu nome no álbum")
        form_album.addRow(QLabel("Autor (opcional):"), self.input_autor)

        self.combo_estilo_capa = QComboBox()
        for item in stamps_album.CAPAS_ALBUM:
            self.combo_estilo_capa.addItem(item["nome"], item["id"])
        self.combo_estilo_capa.currentIndexChanged.connect(self._atualizar_descricao_capa)
        form_album.addRow(QLabel("Estilo da capa:"), self.combo_estilo_capa)

        self.lbl_desc_capa = QLabel("")
        self.lbl_desc_capa.setWordWrap(True)
        StyleManager.estilizar(self.lbl_desc_capa, "color: var(--texto_secundario); font-size: 12px;")
        form_album.addRow("", self.lbl_desc_capa)

        linha_capa = QHBoxLayout()
        linha_capa.setSpacing(10)
        self.lbl_previa_capa = QLabel("Auto")
        self.lbl_previa_capa.setFixedSize(76, 57)
        self.lbl_previa_capa.setAlignment(Qt.AlignCenter)
        StyleManager.estilizar(
            self.lbl_previa_capa,
            "background: var(--superficie_alt); border: 1px solid var(--borda); "
            "border-radius: 6px; color: var(--texto_secundario); font-size: 12px;",
        )
        linha_capa.addWidget(self.lbl_previa_capa)

        coluna_capa = QVBoxLayout()
        coluna_capa.setContentsMargins(0, 0, 0, 0)
        coluna_capa.setSpacing(4)
        self.lbl_info_capa = QLabel("Fotos padrão dos mockups (altere quando quiser).")
        self.lbl_info_capa.setWordWrap(True)
        StyleManager.estilizar(self.lbl_info_capa, "color: var(--texto_secundario); font-size: 12px;")
        coluna_capa.addWidget(self.lbl_info_capa)

        botoes_capa = QHBoxLayout()
        botoes_capa.setSpacing(6)
        self.btn_escolher_capa = QPushButton("Escolher fotos...")
        self.btn_escolher_capa.setCursor(Qt.PointingHandCursor)
        self.btn_escolher_capa.setToolTip(
            "Escolha de 1 a 3 fotografias suas para a capa do álbum (otimizadas e sem coordenadas)."
        )
        self.btn_escolher_capa.clicked.connect(self._escolher_foto_capa)

        self.btn_usar_album_capa = QPushButton("Escolher do álbum...")
        self.btn_usar_album_capa.setCursor(Qt.PointingHandCursor)
        self.btn_usar_album_capa.setToolTip("Escolhe uma figurinha já adicionada como foto de capa.")
        self.btn_usar_album_capa.clicked.connect(self._escolher_capa_do_album)

        self.btn_remover_capa = QPushButton("Restaurar fotos padrão")
        self.btn_remover_capa.setCursor(Qt.PointingHandCursor)
        self.btn_remover_capa.setToolTip("Remove as fotos próprias e restaura as aves padrão dos mockups.")
        self.btn_remover_capa.clicked.connect(self._voltar_capa_automatica)

        botoes_capa.addWidget(self.btn_escolher_capa)
        botoes_capa.addWidget(self.btn_usar_album_capa)
        botoes_capa.addWidget(self.btn_remover_capa)
        botoes_capa.addStretch()
        coluna_capa.addLayout(botoes_capa)
        linha_capa.addLayout(coluna_capa, 1)
        form_album.addRow(QLabel("Foto da capa:"), linha_capa)

        self.input_legenda_capa = QLineEdit()
        self.input_legenda_capa.setPlaceholderText("Opcional: título ou nome da ave na capa")
        form_album.addRow(QLabel("Legenda da capa:"), self.input_legenda_capa)

        self.lbl_url_previa = QLabel()
        self.lbl_url_previa.setWordWrap(True)
        self.lbl_url_previa.setTextInteractionFlags(Qt.TextSelectableByMouse)
        StyleManager.estilizar(self.lbl_url_previa, "color: var(--link); font-size: 12px;")
        form_album.addRow(QLabel("Endereço público:"), self.lbl_url_previa)
        layout.addLayout(form_album)

        linha_opcoes = QHBoxLayout()
        linha_opcoes.setSpacing(16)
        self.chk_noindex = QCheckBox("Não aparecer em buscadores")
        self.chk_noindex.setChecked(True)
        self.chk_noindex.setToolTip(
            "Adiciona a marcação noindex no álbum para evitar indexação por mecanismos de busca."
        )
        self.chk_ocultar_ameacadas = QCheckBox("Proteger localização de espécies ameaçadas")
        self.chk_ocultar_ameacadas.setChecked(True)
        self.chk_ocultar_ameacadas.setToolTip(
            "Ao publicar aves ameaçadas ou do Anexo I da CITES, já deixa marcada a proteção que oculta o município e o GPS exato."
        )
        linha_opcoes.addWidget(self.chk_noindex)
        linha_opcoes.addWidget(self.chk_ocultar_ameacadas)
        linha_opcoes.addStretch()
        layout.addLayout(linha_opcoes)

        # Ações finais do painel
        linha_acoes = QHBoxLayout()
        linha_acoes.setSpacing(8)
        self.btn_criar_album = QPushButton("Criar álbum no servidor")
        self.btn_criar_album.setCursor(Qt.PointingHandCursor)
        self.btn_criar_album.setToolTip(
            "Cria ou atualiza a estrutura, o estilo e as fotos de capa do álbum na sua conta Cloudflare."
        )
        if destaque_primario:
            self.btn_criar_album.setProperty("class", "primario")
        self.btn_criar_album.clicked.connect(self._provisionar_servidor)

        self.btn_abrir_album = QPushButton("Abrir álbum")
        self.btn_abrir_album.setCursor(Qt.PointingHandCursor)
        self.btn_abrir_album.setToolTip("Abre o endereço público do álbum no navegador.")
        self.btn_abrir_album.clicked.connect(self._abrir_album)

        linha_acoes.addWidget(self.btn_criar_album)
        linha_acoes.addWidget(self.btn_abrir_album)
        linha_acoes.addStretch()
        layout.addLayout(linha_acoes)

        self.lbl_status = QLabel("")
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        StyleManager.estilizar(self.lbl_status, "color: var(--texto_secundario); font-size: 12px;")
        layout.addWidget(self.lbl_status)

        self._atualizar_descricao_capa()
        self._atualizar_previa_capa()
        self._atualizar_previa_url()
        self._atualizar_botao_acao()

    def _estilo_capa_selecionado(self) -> str:
        dado = self.combo_estilo_capa.currentData()
        return stamps_album.normalizar_estilo_capa(dado)

    def _caminho_foto_padrao_estilo(self) -> Path:
        estilo = self._estilo_capa_selecionado()
        nome = stamps_album.FOTOS_CAPA_PADRAO_POR_ESTILO.get(estilo, "papagaio.webp")
        return APP_DIR / "assets" / "stamps_capas" / nome

    def _atualizar_descricao_capa(self):
        estilo = self._estilo_capa_selecionado()
        item = next((c for c in stamps_album.CAPAS_ALBUM if c["id"] == estilo), stamps_album.CAPAS_ALBUM[0])
        self.lbl_desc_capa.setText(
            f"{item['descricao']} Visitantes também podem trocar o estilo direto no álbum."
        )
        if hasattr(self, "lbl_previa_capa"):
            self._atualizar_previa_capa()

    def _mostrar_miniatura_arquivo(self, caminho: Path) -> bool:
        if not caminho.is_file():
            self.lbl_previa_capa.setPixmap(QPixmap())
            self.lbl_previa_capa.setText("Padrão")
            return False
        pix = QPixmap(str(caminho))
        if pix.isNull():
            self.lbl_previa_capa.setPixmap(QPixmap())
            self.lbl_previa_capa.setText("Foto")
            return False
        escalada = pix.scaled(
            self.lbl_previa_capa.size(),
            Qt.KeepAspectRatioByExpanding,
            Qt.SmoothTransformation,
        )
        self.lbl_previa_capa.setPixmap(escalada)
        self.lbl_previa_capa.setText("")
        return True

    def _caminhos_pendentes(self) -> list:
        if self._capa_caminhos:
            return list(self._capa_caminhos)
        return [self._capa_caminho] if self._capa_caminho else []

    def _atualizar_previa_capa(self, pasta=None):
        pasta_local = Path(pasta) if pasta is not None else stamps_album.pasta_stamps()
        album = stamps_album.carregar_album(pasta_local)
        figurinhas = album.get("figurinhas") or []
        self.btn_usar_album_capa.setEnabled(bool(figurinhas))

        pendentes = self._caminhos_pendentes()
        if self._capa_acao == "arquivo" and pendentes:
            caminho = Path(pendentes[0])
            self._mostrar_miniatura_arquivo(caminho)
            if len(pendentes) == 1:
                self.lbl_info_capa.setText(f"Foto escolhida (pendente): {caminho.name}")
            else:
                self.lbl_info_capa.setText(
                    f"{len(pendentes)} fotos escolhidas (pendentes): {caminho.name}..."
                )
            self.btn_remover_capa.setEnabled(True)
            return

        if self._capa_acao == "figurinha" and self._capa_figurinha_id:
            alvo = next((f for f in figurinhas if f.get("id") == self._capa_figurinha_id), None)
            if alvo is not None:
                rel = str(alvo.get("thumb") or "").lstrip("/")
                self._mostrar_miniatura_arquivo(pasta_local / rel)
                nome = alvo.get("nome_comum") or alvo.get("nome_cientifico") or alvo["id"]
                self.lbl_info_capa.setText(
                    f"Figurinha escolhida (pendente): #{int(alvo.get('numero') or 0):03d} — {nome}"
                )
                self.btn_remover_capa.setEnabled(True)
                return

        if self._capa_acao == "limpar":
            self._mostrar_miniatura_arquivo(self._caminho_foto_padrao_estilo())
            self.lbl_info_capa.setText("Fotos padrão dos mockups (pendente ao salvar ou atualizar).")
            self.btn_remover_capa.setEnabled(False)
            return

        origem = str(self._capa_salva.get("foto_origem") or "automatica")
        if origem == "personalizada":
            rel = str(self._capa_salva.get("foto_thumb") or "").lstrip("/")
            self._mostrar_miniatura_arquivo(pasta_local / rel)
            qtd = len(self._capa_salva.get("fotos") or [self._capa_salva])
            legenda = self._capa_salva.get("legenda") or "sem legenda"
            if qtd > 1:
                self.lbl_info_capa.setText(f"{qtd} fotos próprias ativas na capa ({legenda}).")
            else:
                self.lbl_info_capa.setText(f"Foto própria ativa na capa ({legenda}).")
            self.btn_remover_capa.setEnabled(True)
            return

        if origem == "figurinha":
            rel = str(self._capa_salva.get("foto_thumb") or "").lstrip("/")
            self._mostrar_miniatura_arquivo(pasta_local / rel)
            num = int(self._capa_salva.get("numero") or 0)
            nome = self._capa_salva.get("nome_comum") or self._capa_salva.get("nome_cientifico") or "Espécie"
            self.lbl_info_capa.setText(f"Figurinha ativa na capa: #{num:03d} — {nome}")
            self.btn_remover_capa.setEnabled(True)
            return

        self._mostrar_miniatura_arquivo(self._caminho_foto_padrao_estilo())
        self.lbl_info_capa.setText("Fotos padrão dos mockups (altere quando quiser).")
        self.btn_remover_capa.setEnabled(False)

    def _escolher_foto_capa(self):
        caminhos, _ = QFileDialog.getOpenFileNames(
            self,
            "Escolher fotos de capa",
            "",
            "Imagens (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff)",
        )
        if not caminhos:
            return
        aviso_limite = len(caminhos) > stamps_album.MAX_FOTOS_CAPA
        selecionados = caminhos[:stamps_album.MAX_FOTOS_CAPA]
        try:
            for c in selecionados:
                stamps_album.preparar_imagens_capa(c)
        except (ValueError, OSError) as e:
            QMessageBox.warning(self, "Imagem inválida", str(e))
            return
        self._capa_acao = "arquivo"
        self._capa_caminhos = list(selecionados)
        self._capa_caminho = selecionados[0]
        self._capa_figurinha_id = ""
        self._atualizar_previa_capa()
        if aviso_limite:
            self._definir_status("Foram usadas apenas as 3 primeiras fotos selecionadas.", "info")

    def _escolher_capa_do_album(self):
        pasta_local = stamps_album.pasta_stamps()
        figurinhas = stamps_album.carregar_album(pasta_local).get("figurinhas") or []
        if not figurinhas:
            self.btn_usar_album_capa.setEnabled(False)
            return
        opcoes = []
        ids = []
        for f in figurinhas:
            num = int(f.get("numero") or 0)
            nome = f.get("nome_comum") or f.get("nome_cientifico") or f.get("id")
            opcoes.append(f"#{num:03d} — {nome}")
            ids.append(f.get("id"))
        escolha, ok = QInputDialog.getItem(
            self,
            "Escolher figurinha de capa",
            "Figurinha:",
            opcoes,
            0,
            False,
        )
        if not ok or not escolha:
            return
        indice = opcoes.index(escolha)
        self._capa_acao = "figurinha"
        self._capa_figurinha_id = ids[indice]
        self._capa_caminho = ""
        self._capa_caminhos = []
        self._atualizar_previa_capa(pasta=pasta_local)

    def _voltar_capa_automatica(self):
        self._capa_acao = "limpar"
        self._capa_caminho = ""
        self._capa_caminhos = []
        self._capa_figurinha_id = ""
        self._atualizar_previa_capa()

    def aplicar_alteracoes_capa_locais(self, pasta=None) -> dict:
        """Persiste localmente as fotos de capa pendentes (usado ao salvar Configurações)."""
        pasta_local = Path(pasta) if pasta is not None else stamps_album.pasta_stamps()
        acao = self._capa_acao
        pendentes = self._caminhos_pendentes()
        if acao == "arquivo" and pendentes:
            stamps_album.definir_fotos_capa(
                pasta_local,
                pendentes,
                legenda=self.input_legenda_capa.text().strip(),
                autor_foto=self.input_autor.text().strip(),
            )
        elif acao == "figurinha" and self._capa_figurinha_id:
            stamps_album.definir_foto_capa_da_figurinha(pasta_local, self._capa_figurinha_id)
        elif acao == "limpar":
            stamps_album.limpar_foto_capa(pasta_local)
        self._capa_acao = ""
        self._capa_caminho = ""
        self._capa_caminhos = []
        self._capa_figurinha_id = ""
        self._capa_salva = stamps_album.obter_capa_album(pasta_local)
        self._atualizar_previa_capa(pasta=pasta_local)
        return dict(self._capa_salva)

    def _atualizar_botao_acao(self):
        if self.conta_pronta():
            self.btn_criar_album.setText("Atualizar álbum no servidor")
        else:
            self.btn_criar_album.setText("Criar álbum no servidor")

    def _url_previa(self) -> str:
        sub_raw = self.input_subdominio.text().strip()
        album_raw = self.input_nome_album.text().strip() or "ibirder-stamps"
        try:
            sub = cf.normalizar_slug(sub_raw) if sub_raw else ""
            album = cf.normalizar_slug(album_raw, padrao="ibirder-stamps")
        except cf.ErroCloudflare:
            return ""
        return cf.url_album(album, sub)

    def _atualizar_previa_url(self):
        url = self._url_previa()
        if url:
            self.lbl_url_previa.setText(url)
            self.btn_abrir_album.setEnabled(True)
        else:
            self.lbl_url_previa.setText("Informe um subdomínio válido (letras minúsculas, números ou hífen).")
            self.btn_abrir_album.setEnabled(False)
        self._atualizar_botao_acao()

    def _definir_status(self, texto: str, tipo: str = "info"):
        if tipo == "ok":
            cor = "var(--sucesso_texto)"
        elif tipo == "erro":
            cor = "var(--erro_texto)"
        else:
            cor = "var(--texto_secundario)"
        self.lbl_status.setText(texto)
        StyleManager.estilizar(self.lbl_status, f"color: {cor}; font-size: 12px;")

    def _atualizar_rotulo_conta(self):
        if self._account_id:
            nome = self._account_name or self._account_id
            self.lbl_conta.setText(f"Conta conectada: {nome}")
        else:
            self.lbl_conta.setText("Conta ainda não verificada.")
        self._atualizar_botao_acao()

    def _definir_ocupado(self, ocupado: bool):
        self.btn_testar.setEnabled(not ocupado)
        self.btn_criar_album.setEnabled(not ocupado)
        self.input_token.setEnabled(not ocupado)

    def _testar_conexao(self):
        token = self.input_token.text().strip()
        if not token:
            self._definir_status("Cole a chave da Cloudflare antes de testar a conexão.", "erro")
            return
        if self._worker_verificar and self._worker_verificar.isRunning():
            return

        self._definir_ocupado(True)
        self._definir_status("Verificando chave na Cloudflare...", "info")
        self._worker_verificar = VerificarContaStampsWorker(token, self)
        self._worker_verificar.concluido.connect(self._ao_verificar_conta)
        self._worker_verificar.falhou.connect(self._ao_falhar_operacao)
        self._worker_verificar.start()

    def _ao_verificar_conta(self, info: dict):
        self._definir_ocupado(False)
        self._account_id = str(info.get("account_id") or "").strip()
        self._account_name = str(info.get("account_name") or "").strip()
        self._atualizar_rotulo_conta()

        subdominio = str(info.get("subdominio") or "").strip()
        if subdominio:
            self.input_subdominio.setText(subdominio)
            self._definir_status(
                f"Conexão validada. Subdomínio encontrado: {subdominio}.workers.dev.",
                "ok",
            )
        else:
            self._definir_status(
                "Conexão validada. Escolha um subdomínio abaixo e clique em Criar álbum no servidor.",
                "ok",
            )

    def _provisionar_servidor(self):
        token = self.input_token.text().strip()
        if not token:
            self._definir_status("Cole a chave da Cloudflare antes de criar o álbum.", "erro")
            return
        subdominio = self.input_subdominio.text().strip()
        if not subdominio:
            self._definir_status("Informe o subdomínio desejado (ex.: aves-joao).", "erro")
            return
        if self._worker_provisionar and self._worker_provisionar.isRunning():
            return

        try:
            sub_slug = cf.normalizar_slug(subdominio)
            album_slug = cf.normalizar_slug(self.input_nome_album.text(), padrao="ibirder-stamps")
        except cf.ErroCloudflare as e:
            self._definir_status(str(e), "erro")
            return

        self.input_subdominio.setText(sub_slug)
        self.input_nome_album.setText(album_slug)

        self._definir_ocupado(True)
        self._definir_status("Publicando alterações do álbum no servidor...", "info")
        self._worker_provisionar = ProvisionarStampsWorker(self.coletar_parametros_provisionamento(), self)
        self._worker_provisionar.progresso.connect(lambda texto: self._definir_status(texto, "info"))
        self._worker_provisionar.concluido.connect(self._ao_provisionar_servidor)
        self._worker_provisionar.falhou.connect(self._ao_falhar_operacao)
        self._worker_provisionar.start()

    def _ao_provisionar_servidor(self, resultado: dict):
        self._definir_ocupado(False)
        self._account_id = str(resultado.get("account_id") or "").strip()
        self._account_name = str(resultado.get("account_name") or "").strip()
        self._capa_acao = ""
        self._capa_caminho = ""
        self._capa_caminhos = []
        self._capa_figurinha_id = ""
        self._capa_salva = stamps_album.obter_capa_album(stamps_album.pasta_stamps())
        self._atualizar_previa_capa()
        self._atualizar_rotulo_conta()
        if resultado.get("subdominio"):
            self.input_subdominio.setText(resultado["subdominio"])
        if resultado.get("nome_album"):
            self.input_nome_album.setText(resultado["nome_album"])
        self._atualizar_previa_url()

        url = resultado.get("url") or self._url_previa()
        self._definir_status(f"Álbum pronto no servidor: {url}", "ok")
        self.conta_configurada.emit(dict(resultado))

    def _ao_falhar_operacao(self, mensagem: str):
        self._definir_ocupado(False)
        self._definir_status(mensagem, "erro")

    def _abrir_album(self):
        url = self._url_previa()
        if url:
            QDesktopServices.openUrl(QUrl(url))

    def carregar_de_config(self, cfg):
        """Preenche o painel com os valores salvos (suporta dicionários parciais)."""
        cfg = cfg or {}
        self.input_token.setText(str(cfg.get("cloudflare_api_token") or ""))
        self._account_id = str(cfg.get("cloudflare_account_id") or "").strip()
        self._account_name = str(cfg.get("cloudflare_account_name") or "").strip()
        self.input_subdominio.setText(str(cfg.get("cloudflare_subdomain") or ""))
        self.input_nome_album.setText(str(cfg.get("stamps_nome_album") or "ibirder-stamps"))
        self.input_titulo_album.setText(str(cfg.get("stamps_titulo_album") or "Meu álbum de aves"))
        self.input_autor.setText(str(cfg.get("stamps_autor") or ""))
        self.chk_noindex.setChecked(bool(cfg.get("stamps_noindex", True)))
        self.chk_ocultar_ameacadas.setChecked(bool(cfg.get("stamps_ocultar_municipio_ameacadas", True)))

        estilo = stamps_album.normalizar_estilo_capa(cfg.get("stamps_capa_estilo"))
        indice = self.combo_estilo_capa.findData(estilo)
        if indice >= 0:
            self.combo_estilo_capa.setCurrentIndex(indice)
        self.input_legenda_capa.setText(str(cfg.get("stamps_capa_legenda") or ""))

        self._capa_acao = ""
        self._capa_caminho = ""
        self._capa_caminhos = []
        self._capa_figurinha_id = ""
        self._capa_salva = stamps_album.obter_capa_album(stamps_album.pasta_stamps())
        self._atualizar_descricao_capa()
        self._atualizar_previa_capa()
        self._atualizar_rotulo_conta()
        self._atualizar_previa_url()

    def coletar_config(self) -> dict:
        """Retorna as chaves de configuração do iBirder Stamps prontas para salvar."""
        return {
            "cloudflare_api_token": self.input_token.text().strip(),
            "cloudflare_account_id": self._account_id,
            "cloudflare_account_name": self._account_name,
            "cloudflare_subdomain": self.input_subdominio.text().strip().lower(),
            "stamps_nome_album": (self.input_nome_album.text().strip().lower() or "ibirder-stamps"),
            "stamps_titulo_album": (self.input_titulo_album.text().strip() or "Meu álbum de aves"),
            "stamps_autor": self.input_autor.text().strip(),
            "stamps_noindex": self.chk_noindex.isChecked(),
            "stamps_ocultar_municipio_ameacadas": self.chk_ocultar_ameacadas.isChecked(),
            "stamps_capa_estilo": self._estilo_capa_selecionado(),
            "stamps_capa_legenda": self.input_legenda_capa.text().strip(),
        }

    def coletar_parametros_provisionamento(self) -> dict:
        """Retorna a configuração do Stamps junto da ação pendente de foto(s) de capa."""
        dados = self.coletar_config()
        pendentes = self._caminhos_pendentes()
        dados.update({
            "capa_acao": self._capa_acao,
            "capa_caminho": pendentes[0] if pendentes else "",
            "capa_caminhos": pendentes,
            "capa_figurinha_id": self._capa_figurinha_id,
        })
        return dados

    def conta_pronta(self) -> bool:
        """Indica se há chave, conta verificada, subdomínio e nome do álbum preenchidos."""
        cfg = self.coletar_config()
        return bool(
            cfg["cloudflare_api_token"]
            and cfg["cloudflare_account_id"]
            and cfg["cloudflare_subdomain"]
            and cfg["stamps_nome_album"]
        )

    def aguardar_workers(self, timeout_ms: int = 2000):
        """Aguarda brevemente as threads em execução antes de fechar o diálogo."""
        for worker in (self._worker_verificar, self._worker_provisionar):
            if worker is not None and worker.isRunning():
                worker.wait(timeout_ms)

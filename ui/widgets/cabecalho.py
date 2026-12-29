"""
Cabeçalho da janela (rebranding, PR 1; plano aprovado em 09/12/2026).

56 px de altura: logo horizontal da marca (no mínimo 160 px de largura, regra do kit), o slogan
em texto ao lado quando há espaço, e os botões Recarregar, Ajuda e Configurações. O logo segue o
modo do tema (e a versão de uma cor no Alto contraste) e troca junto com ele.
"""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QWidget

from core import marca
from core.style_manager import StyleManager, _caminho_assets

ALTURA = 56
SLOGAN = "Identifique e organize suas fotos de aves"
# Abaixo desta largura do cabeçalho o slogan sai (o logo e os botões ficam)
LARGURA_COM_SLOGAN = 1200


class Cabecalho(QWidget):
    """Logo, slogan e botões do topo. Quem liga os botões é a janela."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("cabecalho")
        self.setFixedHeight(ALTURA)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 0, 0, 0)
        layout.setSpacing(StyleManager.SPACING_MD * 2)

        self.btn_inicio = QPushButton("← Início")
        self.btn_inicio.setObjectName("btn_inicio")
        self.btn_inicio.setFixedHeight(36)
        self.btn_inicio.setCursor(Qt.PointingHandCursor)
        self.btn_inicio.setToolTip("Voltar à tela inicial do iBirder")
        self.btn_inicio.setAccessibleName("Voltar à tela inicial")
        layout.addWidget(self.btn_inicio, 0, Qt.AlignVCenter)

        self.lbl_logo = QLabel()
        self.lbl_logo.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.lbl_logo.setAccessibleName("iBirder")
        layout.addWidget(self.lbl_logo, 0, Qt.AlignVCenter)

        self.lbl_slogan = QLabel(SLOGAN)
        self.lbl_slogan.setObjectName("lbl_slogan")
        layout.addWidget(self.lbl_slogan, 0, Qt.AlignVCenter)
        layout.addStretch()

        self.btn_tema = QPushButton()
        self.btn_tema.setObjectName("btn_tema_rapido")
        self.btn_tema.setFixedHeight(36)
        self.btn_tema.setCursor(Qt.PointingHandCursor)
        self.btn_tema.setToolTip("Alternar entre modo escuro e claro")
        self._atualizar_rotulo_tema()

        self.btn_indice = self._botao("icon_indice.svg", "☰", "Índice de fotos",
                                      "Índice de fotos processadas (Ctrl+I)")
        self.btn_reload = self._botao("icon_reload.svg", "⟳", "Recomeçar",
                                      "Recomeçar: limpa a identificação atual")
        self.btn_ajuda = self._botao("icon_help.svg", "?", "Ajuda", "Ajuda: manual, procurar fotos novas e diagnóstico")
        self.btn_config = self._botao("icon_config.svg", "⚙", "Configurações",
                                      "Configurações: aparência e integrações")
        for botao in (self.btn_tema, self.btn_indice, self.btn_reload, self.btn_ajuda, self.btn_config):
            layout.addWidget(botao, 0, Qt.AlignVCenter)

        self.atualizar_logo()
        StyleManager.sinal_tema_alterado().connect(self._ao_mudar_tema)

    def _botao(self, icone, reserva, nome, dica):
        botao = QPushButton()
        botao.setFixedSize(40, 40)
        botao.setProperty("class", "icon-btn")
        botao.setCursor(Qt.PointingHandCursor)
        botao.setToolTip(dica)
        botao.setAccessibleName(nome)
        caminho = _caminho_assets() / icone
        if caminho.exists():
            StyleManager.definir_icone(botao, str(caminho))
            botao.setIconSize(QSize(24, 24))
        else:
            botao.setText(reserva)
        return botao

    def _ao_mudar_tema(self, _id_tema=None):
        self.atualizar_logo()
        self._atualizar_rotulo_tema()

    def _atualizar_rotulo_tema(self):
        tema = StyleManager.tema_atual()
        if tema.escuro:
            self.btn_tema.setText("Claro")
            self.btn_tema.setAccessibleName("Alternar para modo claro")
        else:
            self.btn_tema.setText("Escuro")
            self.btn_tema.setAccessibleName("Alternar para modo escuro")

    def atualizar_logo(self):
        """Logo horizontal do tema ativo, na altura em que atinge a largura mínima do kit."""
        caminho = StyleManager.caminho_logo("horizontal")
        altura = marca.altura_para_largura_minima("horizontal")
        largura = round(altura * marca.PROPORCAO_HORIZONTAL)
        self.lbl_logo.setPixmap(QIcon(caminho).pixmap(QSize(largura, altura), self.devicePixelRatioF()))

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        self.lbl_slogan.setVisible(self.width() >= LARGURA_COM_SLOGAN)

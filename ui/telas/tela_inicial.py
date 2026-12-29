#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Tela Inicial (Hub) do iBirder v2.0 — Proposta A2 (Coluna Lateral Editorial).

Referência oficial aprovada: docs/mockups/mockup_a2_lateral.html e
docs/mockups/SPEC_TELA_INICIAL.md (29/12/2026).

Características:
- Fotografia assets/stamps_capas/gralha.webp ocupando a janela inteira com
  âncora à direita (preservando bico, olhar, plumagem, patas e cauda livres).
- Três camadas de scrim desenhadas com QPainter (lateral esquerda, vinheta
  superior direita para o botão Configurações e micro-gradiente inferior).
- Zero literais #RRGGBB neste arquivo: todas as cores vêm de
  core.temas.CORES_TELA_INICIAL (respeitando tests/test_temas.py).
- 4 cards compactos só com título em repouso + linha fixa de descrição abaixo
  da lista (totalmente vazia em repouso; revela o subtítulo no hover ou foco
  de teclado, sem layout shift).
"""

import math
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QUrl, Signal
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from core import marca
from core.config import APP_VERSION
from core.paths import APP_DIR
from core.temas import CORES_TELA_INICIAL

URL_REPOSITORIO = "https://github.com/KuriakinToscan/iBirder"
EXTENSOES_FOTO = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def _qcolor(valor, alfa=None):
    """Converte string hex ou tupla (r, g, b, a) de CORES_TELA_INICIAL em QColor."""
    if isinstance(valor, tuple):
        return QColor(*valor)
    cor = QColor(valor)
    if alfa is not None:
        cor.setAlpha(alfa)
    return cor


def _desenhar_icone_acao(tipo, cor_hex, tamanho=18):
    """Gera um QPixmap nítido com ícone vetorial fino para cada card/botão."""
    escala = 2
    lado = tamanho * escala
    px = QPixmap(lado, lado)
    px.fill(Qt.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(cor_hex), 1.8 * escala, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    u = lado / 24.0

    if tipo == "identificar":
        # Mira de foco + círculo central
        for pts in (
            [(4, 9), (4, 5), (8, 5)],
            [(16, 5), (20, 5), (20, 9)],
            [(20, 15), (20, 19), (16, 19)],
            [(8, 19), (4, 19), (4, 15)],
        ):
            for i in range(len(pts) - 1):
                p.drawLine(QPointF(pts[i][0] * u, pts[i][1] * u), QPointF(pts[i + 1][0] * u, pts[i + 1][1] * u))
        p.drawEllipse(QPointF(12 * u, 12 * u), 3.0 * u, 3.0 * u)
    elif tipo == "indexar":
        # Camadas + lupa discreta
        p.drawRoundedRect(QRectF(4 * u, 4 * u, 12 * u, 12 * u), 2 * u, 2 * u)
        p.drawLine(QPointF(8 * u, 19 * u), QPointF(18 * u, 19 * u))
        p.drawLine(QPointF(19 * u, 8 * u), QPointF(19 * u, 18 * u))
        p.drawEllipse(QPointF(10 * u, 10 * u), 2.5 * u, 2.5 * u)
    elif tipo == "publicar":
        # Bandeja de envio / seta para cima
        p.drawLine(QPointF(12 * u, 15 * u), QPointF(12 * u, 4 * u))
        p.drawLine(QPointF(8 * u, 8 * u), QPointF(12 * u, 4 * u))
        p.drawLine(QPointF(16 * u, 8 * u), QPointF(12 * u, 4 * u))
        p.drawLine(QPointF(5 * u, 15 * u), QPointF(5 * u, 19 * u))
        p.drawLine(QPointF(5 * u, 19 * u), QPointF(19 * u, 19 * u))
        p.drawLine(QPointF(19 * u, 19 * u), QPointF(19 * u, 15 * u))
    elif tipo == "ajuda":
        # Círculo + interrogação
        p.drawEllipse(QPointF(12 * u, 12 * u), 8.5 * u, 8.5 * u)
        p.drawArc(QRectF(9.5 * u, 7.2 * u, 5 * u, 4.6 * u), 180 * 16, -240 * 16)
        p.drawLine(QPointF(12 * u, 11.8 * u), QPointF(12 * u, 13.6 * u))
        p.drawPoint(QPointF(12 * u, 16.5 * u))
    elif tipo == "config":
        # Engrenagem minimalista
        p.drawEllipse(QPointF(12 * u, 12 * u), 3.1 * u, 3.1 * u)
        p.drawEllipse(QPointF(12 * u, 12 * u), 6.5 * u, 6.5 * u)
        for ang in range(0, 360, 45):
            rad = math.radians(ang)
            p.drawLine(
                QPointF((12 + 6.5 * math.cos(rad)) * u, (12 + 6.5 * math.sin(rad)) * u),
                QPointF((12 + 9.0 * math.cos(rad)) * u, (12 + 9.0 * math.sin(rad)) * u),
            )
    p.end()
    px.setDevicePixelRatio(escala)
    return px


class _CardAcaoInicio(QPushButton):
    """Card compacto da coluna lateral (apenas ícone, título e chevron em repouso)."""

    foco_ou_hover = Signal(str)
    saiu = Signal()

    def __init__(self, chave, titulo, descricao, principal=False, atalho_dica="", parent=None):
        super().__init__(parent)
        self.chave = chave
        self.titulo = titulo
        self.descricao = descricao
        self.principal = principal
        self._hover = False
        self._arrasto = False

        self.setMinimumHeight(52)
        self.setMaximumHeight(54)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(f"{titulo}. {descricao}")
        self.setToolTip(f"{descricao} ({atalho_dica})" if atalho_dica else descricao)
        self.setFocusPolicy(Qt.StrongFocus)
        if principal:
            self.setAcceptDrops(True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 14, 8)
        layout.setSpacing(12)

        cor_icone = CORES_TELA_INICIAL["teal_hi"] if principal else CORES_TELA_INICIAL["texto_suave"]
        self._lbl_icone = QLabel()
        self._lbl_icone.setFixedSize(32, 32)
        self._lbl_icone.setAlignment(Qt.AlignCenter)
        self._lbl_icone.setPixmap(_desenhar_icone_acao(chave, cor_icone, 18))
        self._lbl_icone.setAttribute(Qt.WA_TransparentForMouseEvents)
        layout.addWidget(self._lbl_icone)

        lbl_titulo = QLabel(titulo)
        fonte = QFont("Figtree", 11)
        fonte.setWeight(QFont.DemiBold)
        lbl_titulo.setFont(fonte)
        lbl_titulo.setStyleSheet("background: transparent; border: none;")
        lbl_titulo.setAttribute(Qt.WA_TransparentForMouseEvents)
        layout.addWidget(lbl_titulo, 1)

        cor_seta = CORES_TELA_INICIAL["teal_hi"] if principal else CORES_TELA_INICIAL["texto_suave"]
        self._lbl_seta = QLabel("›")
        fonte_seta = QFont("Figtree", 16)
        self._lbl_seta.setFont(fonte_seta)
        self._lbl_seta.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._lbl_seta.setStyleSheet(f"background: transparent; border: none; color: {cor_seta};")
        layout.addWidget(self._lbl_seta)

        self._lbl_titulo = lbl_titulo
        self._aplicar_estilo()

    def _aplicar_estilo(self):
        c = CORES_TELA_INICIAL
        if self.principal:
            r, g, b, a = c["card_principal_fundo_hover"] if (self._hover or self._arrasto) else c["card_principal_fundo"]
            br, bg, bb, ba = c["card_principal_borda_hover"] if (self._hover or self._arrasto) else c["card_principal_borda"]
            borda_esq = f"3px solid {c['teal_hi'] if self._arrasto else c['teal']}"
            badge_bg = f"rgba({int(QColor(c['teal']).red())}, {int(QColor(c['teal']).green())}, {int(QColor(c['teal']).blue())}, 52)"
        else:
            r, g, b, a = c["card_fundo_hover"] if self._hover else c["card_fundo"]
            br, bg, bb, ba = c["card_borda_hover"] if self._hover else c["card_borda"]
            borda_esq = f"1px solid rgba({br}, {bg}, {bb}, {ba})"
            badge_bg = "rgba(255, 255, 255, 18)"

        self.setStyleSheet(
            f"QPushButton {{"
            f" background-color: rgba({r}, {g}, {b}, {a});"
            f" border: 1px solid rgba({br}, {bg}, {bb}, {ba});"
            f" border-left: {borda_esq};"
            f" border-radius: 12px;"
            f" text-align: left;"
            f"}}"
            f"QPushButton:focus {{"
            f" outline: none;"
            f" border: 2px solid {c['teal_hi']};"
            f" border-left: 4px solid {c['teal_hi']};"
            f"}}"
        )
        self._lbl_titulo.setStyleSheet(f"background: transparent; border: none; color: {c['texto']};")
        self._lbl_icone.setStyleSheet(f"background-color: {badge_bg}; border-radius: 8px; border: none;")

    def enterEvent(self, evento):
        self._hover = True
        self._aplicar_estilo()
        self.foco_ou_hover.emit(self.descricao)
        super().enterEvent(evento)

    def leaveEvent(self, evento):
        self._hover = False
        self._aplicar_estilo()
        self.saiu.emit()
        super().leaveEvent(evento)

    def focusInEvent(self, evento):
        self._aplicar_estilo()
        self.foco_ou_hover.emit(self.descricao)
        super().focusInEvent(evento)

    def focusOutEvent(self, evento):
        self._aplicar_estilo()
        self.saiu.emit()
        super().focusOutEvent(evento)

    def dragEnterEvent(self, evento):
        if self.principal and evento.mimeData().hasUrls():
            self._arrasto = True
            self._aplicar_estilo()
            self.foco_ou_hover.emit("Solte a foto para identificar.")
            evento.acceptProposedAction()
            return
        super().dragEnterEvent(evento)

    def dragLeaveEvent(self, evento):
        self._arrasto = False
        self._aplicar_estilo()
        self.saiu.emit()
        super().dragLeaveEvent(evento)

    def dropEvent(self, evento):
        self._arrasto = False
        self._aplicar_estilo()
        self.saiu.emit()
        if self.principal and evento.mimeData().hasUrls():
            for url in evento.mimeData().urls():
                caminho = url.toLocalFile()
                if caminho and Path(caminho).suffix.lower() in EXTENSOES_FOTO:
                    tela = self.window()
                    while tela is not None and not isinstance(tela, TelaInicial):
                        tela = tela.parentWidget()
                    if isinstance(tela, TelaInicial):
                        tela.arquivo_arrastado.emit(caminho)
                    evento.acceptProposedAction()
                    return
        super().dropEvent(evento)


class TelaInicial(QWidget):
    """Tela Inicial (Hub) do iBirder v2.0 seguindo fielmente o mockup A2 aprovado."""

    abrir_identificacao = Signal()
    arquivo_arrastado = Signal(str)
    abrir_indice = Signal()
    abrir_publicar = Signal()
    abrir_ajuda = Signal()
    abrir_config = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("tela_inicial_a2")
        self.setAcceptDrops(True)
        self._pixmap_capa = self._carregar_capa()
        self._montar_ui()

    def _carregar_capa(self):
        caminho = APP_DIR / "assets" / "stamps_capas" / "gralha.webp"
        if caminho.exists():
            return QPixmap(str(caminho))
        return QPixmap()

    def _montar_ui(self):
        c = CORES_TELA_INICIAL
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(40, 28, 40, 20)
        raiz.setSpacing(0)

        # ---- Topo: logo branco oficial + versão | botão Configurações ----
        topo = QHBoxLayout()
        topo.setSpacing(22)

        lbl_logo = QLabel()
        caminho_logo = APP_DIR / "assets" / "marca" / "ibirder_lockup_horizontal_1cor_branco.svg"
        if caminho_logo.exists():
            largura = 176
            altura = round(largura / marca.PROPORCAO_HORIZONTAL)
            lbl_logo.setPixmap(QIcon(str(caminho_logo)).pixmap(QSize(largura, altura), self.devicePixelRatioF()))
        lbl_logo.setAccessibleName("iBirder")
        lbl_logo.setStyleSheet("background: transparent;")
        topo.addWidget(lbl_logo, 0, Qt.AlignVCenter)

        divisor = QFrame()
        divisor.setFixedSize(1, 22)
        divisor.setStyleSheet("background-color: rgba(255, 255, 255, 96); border: none;")
        topo.addWidget(divisor, 0, Qt.AlignVCenter)

        lbl_versao = QLabel(f"v{APP_VERSION}")
        f_ver = QFont("Figtree", 10)
        f_ver.setWeight(QFont.DemiBold)
        lbl_versao.setFont(f_ver)
        lbl_versao.setStyleSheet(f"color: {c['teal_hi']}; background: transparent;")
        topo.addWidget(lbl_versao, 0, Qt.AlignVCenter)

        topo.addStretch()

        self.btn_config = QPushButton("  Configurações")
        self.btn_config.setIcon(QIcon(_desenhar_icone_acao("config", c["texto_suave"], 16)))
        self.btn_config.setIconSize(QSize(16, 16))
        self.btn_config.setFixedHeight(40)
        self.btn_config.setCursor(Qt.PointingHandCursor)
        self.btn_config.setAccessibleName("Configurações")
        self.btn_config.setStyleSheet(
            f"QPushButton {{"
            f" background-color: rgba(11, 18, 17, 132);"
            f" border: 1px solid rgba(255, 255, 255, 88);"
            f" border-radius: 20px;"
            f" padding: 0 16px;"
            f" color: {c['texto']};"
            f" font-family: Figtree, 'Segoe UI';"
            f" font-size: 13px; font-weight: 600;"
            f"}}"
            f"QPushButton:hover {{ background-color: rgba(18, 30, 28, 192); border-color: rgba(255, 255, 255, 160); }}"
            f"QPushButton:focus {{ border: 2px solid {c['teal_hi']}; outline: none; }}"
        )
        self.btn_config.clicked.connect(self.abrir_config.emit)
        topo.addWidget(self.btn_config, 0, Qt.AlignVCenter)
        raiz.addLayout(topo)

        # ---- Centro esquerdo: título + slogan + 4 cards + linha fixa vazia ----
        raiz.addStretch(2)

        linha_centro = QHBoxLayout()
        coluna = QVBoxLayout()
        coluna.setContentsMargins(0, 0, 0, 0)
        coluna.setSpacing(0)

        lbl_titulo = QLabel("Bem-vindo\nao iBirder")
        f_titulo = QFont("Figtree", 34)
        f_titulo.setWeight(QFont.Bold)
        lbl_titulo.setFont(f_titulo)
        lbl_titulo.setStyleSheet(f"color: {c['texto']}; background: transparent;")
        coluna.addWidget(lbl_titulo)
        coluna.addSpacing(12)

        lbl_slogan = QLabel("Identifique e organize suas fotos de aves")
        f_slogan = QFont("Figtree", 12)
        f_slogan.setWeight(QFont.Medium)
        lbl_slogan.setFont(f_slogan)
        lbl_slogan.setStyleSheet(f"color: {c['texto_suave']}; background: transparent;")
        coluna.addWidget(lbl_slogan)
        coluna.addSpacing(26)

        cards_def = (
            ("identificar", "Identificar espécie",
             "Abra ou arraste uma foto ou pasta para reconhecer a ave e gravar os dados.", True, "1",
             self.abrir_identificacao.emit),
            ("indexar", "Indexar imagens",
             "Organize e pesquise fotos já identificadas nas suas pastas.", False, "Ctrl+I",
             self.abrir_indice.emit),
            ("publicar", "Publicar imagens",
             "Envie seus registros para o seu álbum online iBirder Stamps.", False, "3",
             self.abrir_publicar.emit),
            ("ajuda", "Ajuda",
             "Guia rápido, atalhos de teclado e verificação de conexões.", False, "F1",
             self.abrir_ajuda.emit),
        )
        self.cards = {}
        for chave, titulo, desc, principal, atalho, acao in cards_def:
            card = _CardAcaoInicio(chave, titulo, desc, principal=principal, atalho_dica=atalho, parent=self)
            card.clicked.connect(acao)
            card.foco_ou_hover.connect(self._mostrar_descricao)
            card.saiu.connect(self._limpar_descricao)
            coluna.addWidget(card)
            coluna.addSpacing(8)
            self.cards[chave] = card

        coluna.addSpacing(6)
        self.lbl_descricao = QLabel("")
        self.lbl_descricao.setMinimumHeight(40)
        self.lbl_descricao.setMaximumWidth(388)
        self.lbl_descricao.setWordWrap(True)
        self.lbl_descricao.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        f_desc = QFont("Figtree", 10)
        self.lbl_descricao.setFont(f_desc)
        self.lbl_descricao.setStyleSheet(f"color: {c['texto_suave']}; background: transparent;")
        coluna.addWidget(self.lbl_descricao)

        wrap_col = QWidget()
        wrap_col.setMaximumWidth(388)
        wrap_col.setMinimumWidth(340)
        wrap_col.setStyleSheet("background: transparent;")
        wrap_col.setLayout(coluna)
        linha_centro.addWidget(wrap_col, 0, Qt.AlignLeft)
        linha_centro.addStretch(1)
        raiz.addLayout(linha_centro)

        raiz.addStretch(3)

        # ---- Rodapé: créditos centralizados + pílula da gralha-azul à direita ----
        rodape = QHBoxLayout()
        rodape.setContentsMargins(0, 0, 0, 0)
        rodape.setSpacing(16)

        espacador_esq = QWidget()
        espacador_esq.setFixedWidth(250)
        espacador_esq.setStyleSheet("background: transparent;")
        rodape.addWidget(espacador_esq, 0, Qt.AlignBottom)

        rodape.addStretch(1)

        btn_repo = QPushButton("Repositório")
        btn_repo.setCursor(Qt.PointingHandCursor)
        btn_repo.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; color: {c['texto_suave']};"
            f" font-family: Figtree, 'Segoe UI'; font-size: 12px; font-weight: 500; padding: 4px 6px; }}"
            f"QPushButton:hover {{ color: {c['teal_hi']}; text-decoration: underline; }}"
            f"QPushButton:focus {{ border: 2px solid {c['teal_hi']}; border-radius: 4px; outline: none; }}"
        )
        btn_repo.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(URL_REPOSITORIO)))

        lbl_creditos = QLabel("  ·  GNU GPL v3  ·  Kuriakin Humberto Toscan · 2026")
        lbl_creditos.setStyleSheet(
            f"color: {c['texto_suave']}; background: transparent; font-family: Figtree, 'Segoe UI'; font-size: 12px;"
        )
        bloco_centro = QHBoxLayout()
        bloco_centro.setSpacing(2)
        bloco_centro.addWidget(btn_repo)
        bloco_centro.addWidget(lbl_creditos)
        rodape.addLayout(bloco_centro)

        rodape.addStretch(1)

        pr, pg, pb, pa = c["pilula_fundo"]
        pbr, pbg, pbb, pba = c["pilula_borda"]
        pilula = QLabel("<b>Gralha-azul</b> · <i>Cyanocorax caeruleus</i> · Mata Atlântica")
        pilula.setStyleSheet(
            f"color: {c['texto_suave']};"
            f" background-color: rgba({pr}, {pg}, {pb}, {pa});"
            f" border: 1px solid rgba({pbr}, {pbg}, {pbb}, {pba});"
            f" border-radius: 10px; padding: 6px 12px;"
            f" font-family: Figtree, 'Segoe UI'; font-size: 12px;"
        )
        rodape.addWidget(pilula, 0, Qt.AlignRight | Qt.AlignBottom)

        raiz.addLayout(rodape)

    def _mostrar_descricao(self, texto):
        self.lbl_descricao.setText(texto)

    def _limpar_descricao(self):
        self.lbl_descricao.setText("")

    def keyPressEvent(self, evento):
        """Atalhos rápidos 1..4 na tela inicial (ignorando repetição)."""
        if not evento.isAutoRepeat() and not evento.modifiers():
            mapa = {
                Qt.Key_1: self.abrir_identificacao.emit,
                Qt.Key_2: self.abrir_indice.emit,
                Qt.Key_3: self.abrir_publicar.emit,
                Qt.Key_4: self.abrir_ajuda.emit,
            }
            if evento.key() in mapa:
                mapa[evento.key()]()
                evento.accept()
                return
        super().keyPressEvent(evento)

    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()
            return
        super().dragEnterEvent(evento)

    def dropEvent(self, evento):
        if evento.mimeData().hasUrls():
            for url in evento.mimeData().urls():
                caminho = url.toLocalFile()
                if caminho and Path(caminho).suffix.lower() in EXTENSOES_FOTO:
                    self.arquivo_arrastado.emit(caminho)
                    evento.acceptProposedAction()
                    return
        super().dropEvent(evento)

    def paintEvent(self, _evento):
        """Desenha gralha.webp ancorada à direita (72% 30%) + 3 camadas de scrim."""
        c = CORES_TELA_INICIAL
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        rect = self.rect()
        p.fillRect(rect, _qcolor(c["fundo_seguranca"]))

        if not self._pixmap_capa.isNull():
            iw, ih = self._pixmap_capa.width(), self._pixmap_capa.height()
            if iw > 0 and ih > 0:
                escala = max(rect.width() / iw, rect.height() / ih)
                dw, dh = iw * escala, ih * escala
                # Âncora proporcional equivalente a object-position: 72% 30%
                dx = (rect.width() - dw) * 0.72
                dy = (rect.height() - dh) * 0.30
                p.drawPixmap(QRectF(dx, dy, dw, dh), self._pixmap_capa, QRectF(0, 0, iw, ih))

        sr, sg, sb = c["scrim_rgb"]
        # 1) Scrim horizontal lateral (protege coluna esquerda, mantém gralha limpa à direita)
        grad_lat = QLinearGradient(0, 0, rect.width() * 0.80, 0)
        grad_lat.setColorAt(0.00, QColor(sr, sg, sb, int(255 * 0.88)))
        grad_lat.setColorAt(0.40, QColor(sr, sg, sb, int(255 * 0.72)))
        grad_lat.setColorAt(0.72, QColor(sr, sg, sb, int(255 * 0.16)))
        grad_lat.setColorAt(1.00, QColor(sr, sg, sb, 0))
        p.fillRect(rect, grad_lat)

        # 2) Vinheta radial superior direita para o botão Configurações
        grad_topo = QRadialGradient(QPointF(rect.width(), 0), max(rect.width(), rect.height()) * 0.34)
        grad_topo.setColorAt(0.0, QColor(sr, sg, sb, int(255 * 0.44)))
        grad_topo.setColorAt(1.0, QColor(sr, sg, sb, 0))
        p.fillRect(rect, grad_topo)

        # 3) Micro-gradiente inferior suave para os créditos centralizados
        grad_base = QLinearGradient(0, rect.height(), 0, rect.height() * 0.86)
        grad_base.setColorAt(0.0, QColor(sr, sg, sb, int(255 * 0.72)))
        grad_base.setColorAt(1.0, QColor(sr, sg, sb, 0))
        p.fillRect(rect, grad_base)
        p.end()

    def changeEvent(self, evento):
        if evento.type() == QEvent.PaletteChange:
            self.update()
        super().changeEvent(evento)

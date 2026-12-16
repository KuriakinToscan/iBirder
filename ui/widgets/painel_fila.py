#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Painel "Fila de fotos" (v1.4, da antiga Mesa de trabalho; hoje nos layouts da v1.6).

    Fila de fotos                      [Abrir pasta...]
    Pasta: Saída de campo 2026-10
    3 de 12 gravadas · 2 já tinham registro
    [miniatura] IMG_001.jpg / ✓ Gravada / Turdus rufiventris
    [miniatura] IMG_002.jpg / ▶ Aberta
    [miniatura] IMG_003.jpg / Pendente
    [x] Ir para a próxima ao gravar
                                                 [Pular]

Ao abrir a pasta, uma thread lê as miniaturas e o registro do iBirder de cada foto
(só Pillow, sem ExifTool): as que já foram gravadas antes ficam marcadas e a fila
começa pela primeira pendente. Depois, o painel acompanha o EstadoIdentificacao:
foto aberta vira a atual; foto gravada é marcada e, com a opção ligada, a próxima
pendente abre sozinha.

Vistas (v1.6, `definir_vista`): "lista" (coluna, Foco), "tira" (faixa horizontal
de miniaturas, Mesa de luz) e "grade" (miniaturas grandes em grade, Trilha). A fila e a lógica
são as mesmas; só muda a arrumação. Nas vistas de miniatura, cada foto é um cartão do mesmo
tamanho (`DelegadoCartaoFila`): miniatura quadrada com a foto inteira, selo da situação no
canto e duas linhas (nome do arquivo; espécie ou situação).
"""

import logging
import threading
from pathlib import Path

from PIL import Image, ImageOps
from PySide6.QtCore import QPoint, QRect, QSettings, QSize, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QFontMetrics, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QBoxLayout, QCheckBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
                               QListView, QListWidget, QListWidgetItem, QPushButton, QStyle,
                               QStyledItemDelegate, QStyleOptionViewItem, QVBoxLayout, QWidget)

from core import fila_fotos as ff
from core.style_manager import StyleManager
from ui import estado_identificacao as ei

TAMANHO_MINIATURA = 56

# Vista -> (lado da miniatura em px, cartão desenhado pelo DelegadoCartaoFila)
VISTAS = {
    "lista": (TAMANHO_MINIATURA, False),
    "tira": (88, True),
    "grade": (100, True),  # três por linha na coluna da Trilha
}
VISTA_PADRAO = "lista"

# Tira (Mesa de luz): o lado da miniatura cresce com a altura da janela, de 88 a 136 px
LADO_TIRA_MIN = VISTAS["tira"][0]
LADO_TIRA_MAX = 136
PROPORCAO_TIRA = 0.12


def lado_tira_para(altura):
    """Lado da miniatura da tira para uma janela (ou área) com esta altura."""
    return max(LADO_TIRA_MIN, min(LADO_TIRA_MAX, round(altura * PROPORCAO_TIRA)))


# Dados de cada item para o cartão (além do ícone e do texto completo)
PAPEL_NOME = Qt.UserRole + 1
PAPEL_LINHA2 = Qt.UserRole + 2
PAPEL_SELO = Qt.UserRole + 3
PAPEL_ATUAL = Qt.UserRole + 4  # foto aberta: moldura no cartão

# Selo da situação: (símbolo, token do fundo, token do símbolo); pendente não tem selo
SELOS = {
    "aberta": ("▶", "destaque", "texto_destaque"),
    ff.GRAVADA: ("✓", "sucesso_fundo", "sucesso_texto"),
    ff.JA_GRAVADA: ("✓", "sucesso_fundo", "sucesso_texto"),
    ff.PULADA: ("»", "alerta_fundo", "alerta_texto"),
}

TEXTO_SITUACAO = {
    ff.PENDENTE: "Pendente",
    ff.GRAVADA: "✓ Gravada",
    ff.JA_GRAVADA: "✓ Já tinha registro",
    ff.PULADA: "Pulada",
}


# Teto do lado da miniatura em memória (tira de 136 px numa tela com escala de 200%)
LADO_MINIATURA_MAX = 2 * LADO_TIRA_MAX
# Atraso para refazer a prioridade das miniaturas enquanto a pessoa rola a fila
ATRASO_PRIORIDADE_MS = 150


def lado_miniatura(escala=1.0):
    """
    Lado (px) da miniatura guardada em memória: o maior lado exibido (tira, 136 px) vezes a
    escala da tela do Windows, até 272 px. Mais que isso só gasta memória.
    """
    return min(LADO_MINIATURA_MAX, round(LADO_TIRA_MAX * max(1.0, float(escala))))


def _miniatura(caminho, lado=LADO_MINIATURA_MAX):
    """
    QImage RGB com a foto inteira e o maior lado igual a `lado`, ou None. Sem moldura
    transparente: o cartão centraliza a imagem no quadrado (todos os cartões têm o mesmo
    tamanho). Só a área da foto, no tamanho exibido: a memória cai de 4 a 6 vezes.
    """
    try:
        with Image.open(caminho) as img:
            img.draft("RGB", (lado, lado))  # JPEG: decodifica direto em escala menor
            img = ImageOps.exif_transpose(img).convert("RGB")
            img.thumbnail((lado, lado))
            largura, altura = img.size
            return QImage(img.tobytes(), largura, altura, 3 * largura, QImage.Format_RGB888).copy()
    except Exception as e:
        logging.debug(f"Fila de fotos: sem miniatura para {caminho}: {e}")
        return None


class DelegadoCartaoFila(QStyledItemDelegate):
    """
    Cartão de uma foto nas vistas de miniatura: todos do mesmo tamanho, com a miniatura
    quadrada, o selo da situação no canto e duas linhas elididas (nome do arquivo; espécie
    ou situação). As cores vêm do tema ativo na hora de desenhar.
    """

    MARGEM = 6
    SELO = 22

    def __init__(self, lado, parent=None):
        super().__init__(parent)
        self.lado = lado

    def _fonte_pequena(self, fonte):
        pequena = type(fonte)(fonte)
        pequena.setBold(False)
        pequena.setPointSizeF(max(fonte.pointSizeF() - 1, 7))
        return pequena

    def tamanho(self, fonte):
        """Tamanho fixo do cartão (miniatura + duas linhas + margens)."""
        linhas = QFontMetrics(fonte).height() + QFontMetrics(self._fonte_pequena(fonte)).height()
        return QSize(self.lado + 2 * self.MARGEM + 8, self.lado + 3 * self.MARGEM + linhas + 2)

    def sizeHint(self, option, index):
        return self.tamanho(option.font)

    def paint(self, painter, option, index):
        from core.style_manager import StyleManager
        opcao = QStyleOptionViewItem(option)
        self.initStyleOption(opcao, index)
        estilo = opcao.widget.style() if opcao.widget is not None else None
        # Fundo do item (hover, seleção) pelo estilo, sem ícone e sem texto
        fundo = QStyleOptionViewItem(opcao)
        fundo.text = ""
        fundo.icon = QIcon()
        fundo.features &= ~QStyleOptionViewItem.HasDecoration
        if estilo is not None:
            estilo.drawControl(QStyle.CE_ItemViewItem, fundo, painter, opcao.widget)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        ret = opcao.rect
        foto = QRect(ret.x() + (ret.width() - self.lado) // 2, ret.y() + self.MARGEM, self.lado, self.lado)
        icone = index.data(Qt.DecorationRole)
        if isinstance(icone, QIcon) and not icone.isNull():
            icone.paint(painter, foto, Qt.AlignCenter)
        else:  # miniatura ainda não lida
            painter.setPen(StyleManager.qcor("borda"))
            painter.setBrush(StyleManager.qcor("superficie_alt"))
            painter.drawRoundedRect(foto.adjusted(4, 4, -4, -4), 6, 6)
        if index.data(PAPEL_ATUAL):
            # Foto aberta: moldura na cor de destaque, além do selo e do negrito (não só cor)
            painter.setPen(QPen(StyleManager.qcor("destaque"), 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRect(ret).adjusted(2, 2, -2, -2), 8, 8)
        selo = SELOS.get(index.data(PAPEL_SELO))
        if selo:
            simbolo, token_fundo, token_texto = selo
            area = QRect(foto.right() - self.SELO - 2, foto.top() + 2, self.SELO, self.SELO)
            painter.setPen(StyleManager.qcor("superficie"))
            painter.setBrush(StyleManager.qcor(token_fundo))
            painter.drawEllipse(area)
            fonte_selo = type(opcao.font)(opcao.font)
            fonte_selo.setBold(True)
            painter.setFont(fonte_selo)
            painter.setPen(StyleManager.qcor(token_texto))
            painter.drawText(area, Qt.AlignCenter, simbolo)
        # Duas linhas, elididas na largura do cartão
        largura = ret.width() - 2 * self.MARGEM
        y = foto.bottom() + self.MARGEM
        fonte = opcao.font
        metricas = QFontMetrics(fonte)
        painter.setFont(fonte)
        painter.setPen(StyleManager.qcor("texto"))
        nome = metricas.elidedText(index.data(PAPEL_NOME) or "", Qt.ElideMiddle, largura)
        painter.drawText(QRect(ret.x() + self.MARGEM, y, largura, metricas.height()), Qt.AlignHCenter, nome)
        y += metricas.height()
        pequena = self._fonte_pequena(fonte)
        metricas2 = QFontMetrics(pequena)
        painter.setFont(pequena)
        painter.setPen(StyleManager.qcor("texto_secundario"))
        linha2 = metricas2.elidedText(index.data(PAPEL_LINHA2) or "", Qt.ElideRight, largura)
        painter.drawText(QRect(ret.x() + self.MARGEM, y, largura, metricas2.height()), Qt.AlignHCenter, linha2)
        painter.restore()


class VerificadorFila(QThread):
    """
    Lê o registro do iBirder e a miniatura de cada foto, sem travar a interface, em duas
    passadas: primeiro os registros de todas (rápido, ~0,1 ms por foto), para a fila saber
    o que já foi gravado e abrir a primeira pendente; depois as miniaturas (~35 ms por foto
    de 24 MP), começando pelas que estão à vista (`priorizar`).
    """

    registro_verificado = Signal(int, int, bool, str)  # geração, índice, já gravada, espécie
    registros_concluidos = Signal(int)                 # geração
    miniatura_pronta = Signal(int, int, QImage)        # geração, índice, miniatura (nula se falhou)

    def __init__(self, geracao, caminhos, parent=None, lado=LADO_MINIATURA_MAX):
        super().__init__(parent)
        self.geracao = geracao
        self.caminhos = list(caminhos)
        self.lado = lado
        self._trava = threading.Lock()
        self._prioridade = []

    def priorizar(self, indices):
        """Índices a ler antes dos outros (os visíveis na fila); pode ser chamado de outra thread."""
        with self._trava:
            self._prioridade = [i for i in indices if 0 <= i < len(self.caminhos)]

    def _proximo(self, pendentes):
        with self._trava:
            while self._prioridade:
                indice = self._prioridade.pop(0)
                if indice in pendentes:
                    pendentes.discard(indice)
                    return indice
        indice = min(pendentes)
        pendentes.discard(indice)
        return indice

    def run(self):
        from modules.step6_persistence.registro_ibirder import ler_registro
        for i, caminho in enumerate(self.caminhos):
            if self.isInterruptionRequested():
                return
            registro = ler_registro(caminho)
            especie = (registro or {}).get("dados", {}).get(("Taxonomia", "ScientificName"), "")
            self.registro_verificado.emit(self.geracao, i, registro is not None, especie)
        self.registros_concluidos.emit(self.geracao)
        pendentes = set(range(len(self.caminhos)))
        while pendentes:
            if self.isInterruptionRequested():
                return
            indice = self._proximo(pendentes)
            self.miniatura_pronta.emit(self.geracao, indice,
                                       _miniatura(self.caminhos[indice], self.lado) or QImage())


class _RotuloEncolhivel(QLabel):
    """
    QLabel que, sem quebra de linha, não exige a largura do texto todo: encolhe com "…" e mostra o
    texto inteiro na dica (na barra da tira, com Segoe UI, a dica levava a Mesa de luz além de 1366 px).
    """

    def setText(self, texto):
        super().setText(texto)
        self.setToolTip(texto)

    def minimumSizeHint(self):
        dica = super().minimumSizeHint()
        if self.wordWrap():
            return dica
        return QSize(min(dica.width(), 120), dica.height())

    def paintEvent(self, evento):
        if self.wordWrap() or self.width() >= super().sizeHint().width():
            super().paintEvent(evento)
            return
        pintor = QPainter(self)
        area = self.contentsRect()
        texto = self.fontMetrics().elidedText(self.text(), Qt.ElideRight, area.width())
        self.style().drawItemText(pintor, area, int(self.alignment()), self.palette(), self.isEnabled(),
                                  texto, self.foregroundRole())
        pintor.end()


class PainelFila(QFrame):
    """Lista das fotos da pasta; pede à janela para abrir uma foto com `abrir_foto`."""

    abrir_foto = Signal(str)
    atual_ativada = Signal()  # clique na foto que já está aberta (não abre de novo)
    fila_alterada = Signal()  # pasta carregada, foto aberta, gravada ou pulada (botões de fora acompanham)

    def __init__(self, estado=None, parent=None):
        super().__init__(parent)
        self.setProperty("class", "painel")
        StyleManager.apply_shadow(self)
        self.fila = ff.FilaFotos()
        self.settings = QSettings("iBirder", "App")
        self._geracao = 0
        self._verificador = None
        self._verificados = 0
        self._caminho_aberto = None
        self.vista = VISTA_PADRAO
        self._lado_tira = LADO_TIRA_MIN

        # Três blocos (cabeçalho, lista, rodapé), um embaixo do outro. Na vista "tira", o
        # cabeçalho e o rodapé viram uma barra só, acima das miniaturas (que ficam com a largura toda)
        layout = QVBoxLayout(self)
        self._layout = layout
        layout.setContentsMargins(12, 18, 12, 12)
        layout.setSpacing(StyleManager.SPACING_SM)

        self._barra = QWidget()
        self._layout_barra = QHBoxLayout(self._barra)
        self._layout_barra.setContentsMargins(0, 0, 0, 0)
        self._layout_barra.setSpacing(StyleManager.SPACING_LG)
        self._barra.hide()
        layout.addWidget(self._barra)

        self._bloco_cabecalho = QWidget()
        layout_cabecalho = QBoxLayout(QBoxLayout.TopToBottom, self._bloco_cabecalho)
        self._layout_cabecalho = layout_cabecalho
        layout_cabecalho.setContentsMargins(0, 0, 0, 0)
        layout_cabecalho.setSpacing(StyleManager.SPACING_SM)
        layout.addWidget(self._bloco_cabecalho)

        topo = QHBoxLayout()
        topo.setSpacing(StyleManager.SPACING_MD)
        titulo = QLabel("Fila de fotos")
        titulo.setProperty("class", "lbl-titulo-sessao")
        topo.addWidget(titulo, 1)
        self.btn_abrir = QPushButton("Abrir pasta...")
        self.btn_abrir.setCursor(Qt.PointingHandCursor)
        self.btn_abrir.setToolTip("Escolher a pasta com as fotos da saída de campo (Ctrl+Shift+O)")
        self.btn_abrir.clicked.connect(self.escolher_pasta)
        topo.addWidget(self.btn_abrir)
        layout_cabecalho.addLayout(topo)

        self.lbl_pasta = _RotuloEncolhivel("Abra uma pasta de fotos.")
        self.lbl_pasta.setToolTip(self.lbl_pasta.text())
        self.lbl_pasta.setWordWrap(True)
        self.lbl_pasta.setProperty("class", "lbl-placeholder")
        layout_cabecalho.addWidget(self.lbl_pasta)
        self.lbl_resumo = QLabel()
        self.lbl_resumo.setWordWrap(True)
        StyleManager.estilizar(self.lbl_resumo, "color: var(--texto_secundario); font-size: 12px;")
        self.lbl_resumo.setVisible(False)
        layout_cabecalho.addWidget(self.lbl_resumo)

        self.lista = QListWidget()
        self.lista.setObjectName("lista_fila")
        self.lista.setIconSize(QSize(TAMANHO_MINIATURA, TAMANHO_MINIATURA))
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.lista.setToolTip("Clique duas vezes (ou Enter) para abrir a foto")
        self.lista.itemActivated.connect(self._ao_ativar_item)
        self._delegado_texto = self.lista.itemDelegate()
        self._delegados = {vista: DelegadoCartaoFila(lado, self.lista)
                           for vista, (lado, cartao) in VISTAS.items() if cartao}
        layout.addWidget(self.lista, 1)
        # Ao rolar, as miniaturas que entram à vista passam na frente (com um pequeno atraso)
        self._timer_prioridade = QTimer(self)
        self._timer_prioridade.setSingleShot(True)
        self._timer_prioridade.setInterval(ATRASO_PRIORIDADE_MS)
        self._timer_prioridade.timeout.connect(self._priorizar_visiveis)
        self.lista.verticalScrollBar().valueChanged.connect(self._agendar_prioridade)
        self.lista.horizontalScrollBar().valueChanged.connect(self._agendar_prioridade)

        self._bloco_rodape = QWidget()
        layout_rodape = QBoxLayout(QBoxLayout.TopToBottom, self._bloco_rodape)
        self._layout_rodape = layout_rodape
        layout_rodape.setContentsMargins(0, 0, 0, 0)
        layout_rodape.setSpacing(StyleManager.SPACING_SM)
        layout.addWidget(self._bloco_rodape)
        self.cb_avancar = QCheckBox("Ir para a próxima ao gravar")
        self.cb_avancar.setChecked(self.settings.value("fila/avancar", True, type=bool))
        self.cb_avancar.toggled.connect(lambda v: self.settings.setValue("fila/avancar", v))
        layout_rodape.addWidget(self.cb_avancar)
        rodape = QHBoxLayout()
        self.btn_pular = QPushButton("Pular")
        self.btn_pular.setCursor(Qt.PointingHandCursor)
        self.btn_pular.setToolTip("Deixar esta foto para depois e abrir a próxima pendente")
        self.btn_pular.setEnabled(False)
        self.btn_pular.clicked.connect(self.pular)
        rodape.addWidget(self.btn_pular, 0, Qt.AlignRight)
        layout_rodape.addLayout(rodape)

        if estado is not None:
            self.conectar_estado(estado)

    # --- Vista ---

    def definir_vista(self, vista):
        """Arruma o painel como "lista", "tira" ou "grade" (cada layout escolhe a sua)."""
        if vista not in VISTAS:
            raise ValueError(f"Vista desconhecida: {vista}")
        self.vista = vista
        lado, cartao = VISTAS[vista]
        lista = self.lista
        tira = vista == "tira"
        if tira:
            lado = self._lado_tira
        # Limites de tamanho de um layout anterior não valem no próximo
        self.setMinimumSize(0, 0)
        self.setMaximumSize(16777215, 16777215)
        lista.setMinimumHeight(0)
        lista.setMaximumHeight(16777215)
        lista.setIconSize(QSize(lado, lado))
        # A tira vazia esconde a lista (ajustar_tira_vazia); as outras vistas sempre a mostram
        lista.setVisible(True)
        self.mostrar_pular(True)  # cada layout decide de novo (a Trilha usa o da barra inferior)
        self._montar_barra(tira)
        if not cartao:
            lista.setItemDelegate(self._delegado_texto)
            lista.setViewMode(QListView.ListMode)
            lista.setFlow(QListView.TopToBottom)
            lista.setWrapping(False)
            lista.setGridSize(QSize())
            lista.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            lista.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        else:
            delegado = self._delegados[vista]
            lista.setItemDelegate(delegado)
            lista.setViewMode(QListView.IconMode)
            lista.setMovement(QListView.Static)
            lista.setResizeMode(QListView.Adjust)
            lista.setFlow(QListView.LeftToRight)
            lista.setWrapping(not tira)
            lista.setUniformItemSizes(True)
            lista.setSpacing(0)
            lista.setGridSize(delegado.tamanho(lista.font()) + QSize(4, 4))
            lista.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded if tira else Qt.ScrollBarAlwaysOff)
            lista.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff if tira else Qt.ScrollBarAsNeeded)
        self.lbl_pasta.setVisible(not tira or not self.fila.itens)
        for i in range(len(self.fila)):
            self._atualizar_item(i)
        if tira:
            self.ajustar_tira_vazia()

    def mostrar_pular(self, visivel):
        """Mostra ou esconde o Pular do próprio painel (a Trilha tem o dela, na barra inferior)."""
        self.btn_pular.setVisible(visivel)

    def definir_lado_tira(self, lado):
        """Lado da miniatura na tira (a Mesa de luz passa `lado_tira_para(altura da área)`)."""
        lado = max(LADO_TIRA_MIN, min(LADO_TIRA_MAX, int(lado)))
        if lado == self._lado_tira:
            return
        self._lado_tira = lado
        self._delegados["tira"].lado = lado
        if self.vista == "tira":
            self.lista.setIconSize(QSize(lado, lado))
            self.lista.setGridSize(self._delegados["tira"].tamanho(self.lista.font()) + QSize(4, 4))
            self.ajustar_tira_vazia()

    def _montar_barra(self, tira):
        """Na tira, cabeçalho e rodapé numa barra acima das miniaturas; nas outras, nos extremos."""
        for bloco in (self._bloco_cabecalho, self._bloco_rodape):
            self._layout.removeWidget(bloco)
            self._layout_barra.removeWidget(bloco)
        direcao = QBoxLayout.LeftToRight if tira else QBoxLayout.TopToBottom
        self._layout_cabecalho.setDirection(direcao)
        self._layout_rodape.setDirection(direcao)
        self._layout_cabecalho.setSpacing(StyleManager.SPACING_LG if tira else StyleManager.SPACING_SM)
        self._layout_rodape.setSpacing(StyleManager.SPACING_LG if tira else StyleManager.SPACING_SM)
        self.lbl_resumo.setWordWrap(not tira)
        self.lbl_pasta.setWordWrap(not tira)  # na barra da tira, uma linha (quebrada, era cortada)
        if tira:
            self._layout_barra.addWidget(self._bloco_cabecalho, 1)
            self._layout_barra.addWidget(self._bloco_rodape, 0)
            self._layout.setContentsMargins(12, 10, 12, 10)
        else:
            self._layout.insertWidget(self._layout.indexOf(self.lista), self._bloco_cabecalho)
            self._layout.addWidget(self._bloco_rodape)
            self._layout.setContentsMargins(12, 18, 12, 12)
        self._barra.setVisible(tira)

    def altura_lista_tira(self):
        """Altura da faixa de miniaturas: um cartão, a barra de rolagem e as bordas."""
        lista = self.lista
        rolagem = lista.style().pixelMetric(QStyle.PM_ScrollBarExtent, None, lista)
        return lista.gridSize().height() + rolagem + 2 * lista.frameWidth() + 8

    def ajustar_tira_vazia(self):
        """
        Vista "tira": sem fotos, a lista vazia some e a tira fica só com a barra (Abrir pasta,
        opções), na altura mínima; com fotos, a faixa de miniaturas com um cartão inteiro de altura.
        Só mexe na diagramação.
        """
        if self.vista != "tira":
            return
        vazia = self.lista.count() == 0
        self.lista.setVisible(not vazia)
        if not vazia:
            self.lista.setFixedHeight(self.altura_lista_tira())
        self._layout.activate()
        self.setFixedHeight(max(self._layout.minimumSize().height(), 48))

    # --- Pasta ---

    def escolher_pasta(self):
        inicial = self.settings.value("last_folder", "")
        pasta = QFileDialog.getExistingDirectory(self, "Abrir pasta de fotos", inicial)
        if pasta:
            self.carregar_pasta(pasta)

    def carregar_pasta(self, pasta, caminhos=None):
        """Monta a fila da pasta e verifica as fotos em segundo plano (abre a primeira pendente no fim)."""
        self._parar_verificacao()
        self.fila = ff.FilaFotos(pasta, caminhos)
        self.fila.atual = self.fila.indice_de(self._caminho_aberto)
        self.settings.setValue("last_folder", str(pasta))
        self.lista.clear()
        for item in self.fila.itens:
            QListWidgetItem(self.lista)
        for i in range(len(self.fila)):
            self._atualizar_item(i)
        self.lbl_pasta.setText(f"Pasta: {Path(pasta).name}")
        self.lbl_pasta.setVisible(self.vista != "tira")
        self.lbl_pasta.setProperty("class", "")
        StyleManager.estilizar(self.lbl_pasta, "color: var(--texto); font-weight: 600;")
        self.lbl_resumo.setVisible(True)
        logging.info(f"Fila de fotos: {len(self.fila)} fotos em {pasta}")
        if not self.fila.itens:
            self.lbl_resumo.setText("Nenhuma foto JPG ou PNG nesta pasta.")
            self._atualizar_botoes()
            return
        self.lbl_resumo.setText(f"Verificando as fotos... 0 de {len(self.fila)}")
        self._geracao += 1
        self._verificados = 0
        tela = self.screen() or QApplication.primaryScreen()
        escala = tela.devicePixelRatio() if tela is not None else 1.0  # vale com o painel escondido
        self._verificador = VerificadorFila(self._geracao, [it.caminho for it in self.fila.itens], self,
                                            lado=lado_miniatura(escala))
        self._verificador.registro_verificado.connect(self._ao_verificar_registro)
        self._verificador.registros_concluidos.connect(self._ao_concluir_registros)
        self._verificador.miniatura_pronta.connect(self._ao_receber_miniatura)
        self._verificador.priorizar(self.indices_visiveis())
        self._verificador.start()
        self._atualizar_botoes()

    def _parar_verificacao(self):
        if self._verificador is not None and self._verificador.isRunning():
            self._verificador.requestInterruption()
            self._verificador.wait(2000)
        self._verificador = None

    def _ao_verificar_registro(self, geracao, indice, ja_gravada, especie):
        if geracao != self._geracao or indice >= len(self.fila):
            return  # resposta de uma pasta anterior
        item = self.fila.itens[indice]
        if ja_gravada and item.situacao == ff.PENDENTE:
            self.fila.marcar(indice, ff.JA_GRAVADA, especie=especie)
            self._atualizar_item(indice)
        self._verificados += 1
        if self._verificados % 50 == 0 or self._verificados == len(self.fila):  # pasta grande: mostra que está andando sem redesenhar a cada foto
            self.lbl_resumo.setText(f"Verificando as fotos... {self._verificados} de {len(self.fila)}")

    def _ao_concluir_registros(self, geracao):
        """Registros lidos: resumo final e a primeira pendente abre já (as miniaturas seguem chegando)."""
        if geracao != self._geracao:
            return
        self._atualizar_resumo()
        if self.fila.atual is None:
            self.ir_para_proxima()

    def _ao_receber_miniatura(self, geracao, indice, miniatura):
        if geracao != self._geracao or indice >= len(self.fila) or miniatura.isNull():
            return
        self.lista.item(indice).setIcon(QIcon(QPixmap.fromImage(miniatura)))

    def indices_visiveis(self, margem=1):
        """
        Índices das fotos à vista na fila, mais `margem` "telas" de vizinhança, em ordem
        (para as miniaturas visíveis serem lidas primeiro).
        """
        lista = self.lista
        total = lista.count()
        if total == 0:
            return []
        area = lista.viewport().rect()
        primeiro = lista.indexAt(area.topLeft() + QPoint(2, 2)).row()
        ultimo = lista.indexAt(area.bottomRight() - QPoint(2, 2)).row()
        if primeiro < 0:
            primeiro = 0
        if ultimo < 0:  # última linha incompleta ou área maior que a fila: anda até sair da área
            ultimo = primeiro
            for i in range(primeiro + 1, total):
                if not lista.visualRect(lista.model().index(i, 0)).intersects(area):
                    break
                ultimo = i
        janela = ultimo - primeiro + 1
        fim = min(total - 1, ultimo + margem * janela)
        inicio = max(0, primeiro - margem * janela)
        return list(range(primeiro, ultimo + 1)) + list(range(ultimo + 1, fim + 1)) + list(range(inicio, primeiro))

    def _agendar_prioridade(self, *_):
        if self._verificador is not None and self._verificador.isRunning():
            self._timer_prioridade.start()

    def _priorizar_visiveis(self):
        if self._verificador is not None and self._verificador.isRunning():
            self._verificador.priorizar(self.indices_visiveis())

    # --- Navegação ---

    def ir_para_proxima(self):
        """Abre a próxima foto pendente; avisa quando a fila acabou."""
        indice = self.fila.proxima()
        if indice is None:
            if self.fila.itens:
                self.lbl_resumo.setText(f"Fila concluída. {self.fila.resumo()}")
            return
        self._abrir(indice)

    def abrir_vizinha(self, passo):
        """
        Abre a foto anterior (passo -1) ou a seguinte (+1) da pasta, qualquer que seja a
        situação dela (setas ← → da Mesa de luz). Sem foto aberta, começa pela primeira.
        Devolve False quando não há para onde ir.
        """
        if not self.fila.itens:
            return False
        atual = self.fila.atual
        indice = 0 if atual is None else atual + passo
        if not 0 <= indice < len(self.fila.itens):
            return False
        self._abrir(indice)
        return True

    def pular(self):
        if self.fila.atual is not None and self.fila.itens[self.fila.atual].situacao == ff.PENDENTE:
            self.fila.marcar(self.fila.atual, ff.PULADA)
            self._atualizar_item(self.fila.atual)
            self._atualizar_resumo()
        self.ir_para_proxima()

    def _ao_ativar_item(self, item_lista):
        self._ativar(self.lista.row(item_lista))

    def _ativar(self, indice):
        """Clique duplo/Enter numa foto: a já aberta não é aberta de novo (nada de nova consulta)."""
        if indice is None or not 0 <= indice < len(self.fila.itens):
            return
        if indice == self.fila.atual:
            self.atual_ativada.emit()
            return
        self._abrir(indice)

    def _abrir(self, indice):
        item = self.fila.itens[indice]
        if item.situacao == ff.PULADA:
            self.fila.marcar(indice, ff.PENDENTE)  # voltou para ela: deixa de estar pulada
            self._atualizar_resumo()
        self.lista.setCurrentRow(indice)
        self.lista.scrollToItem(self.lista.item(indice))
        self.abrir_foto.emit(str(item.caminho))

    def avanca_ao_gravar(self):
        """A janela pergunta antes de gravar: a próxima foto vai abrir sozinha depois?"""
        return (self.isVisible() and self.cb_avancar.isChecked() and self.fila.atual is not None
                and self.fila.proxima() is not None)

    # --- Estado da identificação ---

    def conectar_estado(self, estado):
        self._estado = estado
        estado.alterado.connect(self._ao_mudar_estado)

    def _ao_mudar_estado(self):
        estado = self._estado
        if estado.etapa == ei.IDENTIFICANDO and estado.caminho != self._caminho_aberto:
            self._definir_atual(estado.caminho)
        elif estado.etapa == ei.SEM_FOTO and self._caminho_aberto is not None:
            self._definir_atual(None)
        elif estado.etapa == ei.GRAVADA and self.fila.atual is not None:
            indice = self.fila.atual
            if self.fila.itens[indice].situacao == ff.GRAVADA and estado.caminho == self._caminho_aberto:
                return  # mesma gravação já registrada
            avancar = self.avanca_ao_gravar()
            self.fila.marcar(indice, ff.GRAVADA, caminho=estado.caminho, especie=estado.nome_cientifico or "")
            self._caminho_aberto = estado.caminho  # a foto pode ter sido renomeada
            self._atualizar_item(indice)
            self._atualizar_resumo()
            if avancar:
                QTimer.singleShot(0, self.ir_para_proxima)  # depois que a janela terminar a gravação

    def _definir_atual(self, caminho):
        self._caminho_aberto = caminho
        anterior, self.fila.atual = self.fila.atual, self.fila.indice_de(caminho)
        for indice in {anterior, self.fila.atual} - {None}:
            self._atualizar_item(indice)
        if self.fila.atual is not None:
            self.lista.setCurrentRow(self.fila.atual)
        self._atualizar_botoes()

    # --- Aparência da lista ---

    def _atualizar_item(self, indice):
        item = self.fila.itens[indice]
        situacao = TEXTO_SITUACAO[item.situacao]
        selo = item.situacao
        if indice == self.fila.atual and item.situacao in (ff.PENDENTE, ff.PULADA):
            situacao, selo = "▶ Aberta", "aberta"
        texto = situacao + (f"\n{item.especie}" if item.especie else "")  # linha própria: coluna estreita
        linha = self.lista.item(indice)
        linha.setText(f"{item.nome}\n{texto}")
        linha.setToolTip(f"{item.caminho}\n{texto}")
        # Cartão (tira e grade): nome do arquivo; espécie, ou a situação; selo no canto da foto
        linha.setData(PAPEL_NOME, item.nome)
        linha.setData(PAPEL_LINHA2, item.especie or situacao)
        linha.setData(PAPEL_SELO, selo)
        linha.setData(PAPEL_ATUAL, indice == self.fila.atual)
        fonte = linha.font()
        fonte.setBold(indice == self.fila.atual)
        linha.setFont(fonte)

    def _atualizar_resumo(self):
        self.lbl_resumo.setText(self.fila.resumo())
        self.fila_alterada.emit()

    def _atualizar_botoes(self):
        self.btn_pular.setEnabled(bool(self.fila.itens))
        self.fila_alterada.emit()

    def encerrar(self):
        """Para a verificação em andamento (ao fechar a janela)."""
        self._parar_verificacao()

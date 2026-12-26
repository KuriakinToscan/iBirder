#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Layout "Foco" (proposta 4 do redesenho, v1.6; revisto em 28/11/2026): a foto grande no
centro e nada por cima dela. Pensado para o teclado.

    [cabeçalho]
    +--------+--------------------------------------+------------------+
    | [fila] |                         [? Atalhos]  | identificação    |
    |        |     sua foto (zoom: roda, + - 0)     | candidatas       |
    |        |                                      |   ou a ficha     |
    |        |                                      | Ficha ›  Gravar  |
    +--------+--------------------------------------+------------------+

- Palco: `PalcoFoto` espelha o card da foto em tamanho grande. O card fica guardado (fora
  de vista) neste layout: a foto já está no palco e não precisa aparecer duas vezes.
- Coluna da direita: identificação em cima e, embaixo, as candidatas (cartões) ou a ficha
  da espécie (abas Referência, Sobre, Classificação, Mapa, Sons). Com a ficha aberta, a
  coluna se alarga (`PROPORCAO_FICHA` da largura) e o palco encolhe, com a foto inteira:
  antes a ficha era uma gaveta por cima da foto.
- Fila (coluna à esquerda), com pasta aberta. Em janela estreita (< `LARGURA_FILA_AUTO`)
  ela começa recolhida num botão "Fila"; a tecla F mostra e esconde.

Atalhos deste layout (a lista aparece com ? ou F1): I abre e fecha a ficha, F mostra a
fila, Esc fecha a ficha e a lista, ← → trocam de foto, + − 0 dão zoom. Os da janela
(Ctrl+O, Ctrl+Shift+O, Ctrl+K, Ctrl+S) continuam valendo. Letras sem modificador não
disparam num campo de texto (o campo fica com elas).
"""

import shiboken6
from PySide6.QtCore import QEvent, QObject, QSize, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QStackedWidget,
                               QTabWidget, QVBoxLayout, QWidget)

from core.style_manager import StyleManager
from ui import estado_identificacao as ei
from ui.layouts.base import Layout, Paineis, coluna_rolavel
from ui.widgets.componentes_layout import ColunaFotos, Sobreposicao
from ui.widgets.palco_foto import PalcoFoto

LARGURA_COLUNA = 380        # coluna da direita com as candidatas
PROPORCAO_FICHA = 0.36      # coluna da direita com a ficha aberta (da largura da janela)
LARGURA_FICHA_MIN = 520
LARGURA_FICHA_MAX = 760
ALTURA_IDENTIFICACAO_FICHA = 200  # com a ficha aberta, a identificação fica compacta (rola)...
PROPORCAO_IDENTIFICACAO_FICHA = 0.25  # ...ou um quarto da altura, em janela alta
LARGURA_FILA = 260
LARGURA_FILA_AUTO = 1500    # abaixo disso a fila começa recolhida
PAGINA_CANDIDATAS, PAGINA_FICHA = 0, 1

ATALHOS = (
    ("Ctrl+O", "abrir uma foto"),
    ("Ctrl+Shift+O", "abrir uma pasta"),
    ("← →", "foto anterior e seguinte da pasta"),
    ("Ctrl+K", "digitar ou buscar a espécie"),
    ("I", "abrir e fechar a ficha da espécie"),
    ("F", "mostrar e esconder a fila"),
    ("+  −  0", "aproximar, afastar e ajustar a foto"),
    ("Ctrl+S", "gravar os dados na foto"),
    ("Esc", "fechar a ficha e esta lista"),
    ("?  ou  F1", "mostrar esta lista"),
)


class _RolagemNatural(QScrollArea):
    """
    Área de rolagem que pede a altura do conteúdo: a identificação aparece inteira quando
    cabe (as candidatas ficam com o resto) e só rola quando falta espaço ou na ficha aberta.
    """

    def __init__(self, widget, parent=None):
        super().__init__(parent)
        self.setObjectName("area_rolagem")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        conteudo = QWidget()
        conteudo.setObjectName("container_rolagem")
        layout = QVBoxLayout(conteudo)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(widget)
        self.setWidget(conteudo)
        conteudo.installEventFilter(self)

    def eventFilter(self, objeto, evento):
        if objeto is self.widget() and evento.type() == QEvent.LayoutRequest:
            self.updateGeometry()  # o conteúdo mudou de altura (aviso, candidatas...)
        return super().eventFilter(objeto, evento)

    def sizeHint(self):
        conteudo = self.widget()
        if conteudo is None:
            return super().sizeHint()
        largura = self.viewport().width() or conteudo.sizeHint().width()
        layout = conteudo.layout()
        altura = layout.heightForWidth(largura) if layout is not None and layout.hasHeightForWidth() else -1
        return QSize(super().sizeHint().width(), max(altura, conteudo.sizeHint().height()) + 2)

    def minimumSizeHint(self):
        return QSize(super().minimumSizeHint().width(), 80)


class _ControleFoco(QObject):
    """Atalhos do Foco, ficha na coluna da direita e o que aparece conforme a etapa."""

    def __init__(self, raiz, p: Paineis, estado, palco, coluna, paginas, rolagem_id, btn_ficha,
                 caixa_fila, btn_fila, lista_atalhos, abas_ficha):
        super().__init__(raiz)
        self.raiz = raiz
        self.p = p
        self.estado = estado
        self.palco = palco
        self.pilula = coluna  # nome antigo: a coluna do resultado
        self.paginas = paginas
        self.rolagem_id = rolagem_id
        self.btn_ficha = btn_ficha
        self.caixa_fila = caixa_fila
        self.btn_fila = btn_fila
        self.lista_atalhos = lista_atalhos
        self.abas_ficha = abas_ficha
        self._fila_preferida = None  # None: decide pela largura da janela; F fixa a escolha
        atalhos = (
            ("I", self.alternar_ficha),
            ("F", self.alternar_fila),
            ("Esc", self.fechar_sobreposicoes),
            ("?", self.alternar_atalhos),
            ("F1", self.alternar_atalhos),
            ("Left", lambda: self.navegar(-1)),
            ("Right", lambda: self.navegar(1)),
        )
        self.atalhos = {}
        for tecla, acao in atalhos:
            atalho = QShortcut(QKeySequence(tecla), raiz)
            atalho.setContext(Qt.WidgetWithChildrenShortcut)
            atalho.activated.connect(acao)
            self.atalhos[tecla] = atalho
        paginas.currentChanged.connect(self._ao_trocar_pagina)  # também por _mostrar_widget (Ctrl+K)
        raiz.installEventFilter(self)
        if estado is not None:
            estado.etapa_alterada.connect(self._ao_mudar_etapa)
            # Métodos (não lambdas): as conexões somem junto com o layout; estado e fila continuam
            estado.especie_confirmada.connect(self.abrir_ficha)
            self._ao_mudar_etapa(estado.etapa)
        else:
            self._ao_mudar_etapa(ei.SEM_FOTO)
        self._ao_trocar_pagina(paginas.currentIndex())

    # --- Etapas ---

    def _vivo(self, widget):
        """Na troca de layout, a raiz destrói os filhos antes deste controle: o estado e a fila
        (que continuam vivos) ainda podem emitir nesse intervalo."""
        return widget is not None and shiboken6.isValid(widget)

    def _ao_mudar_etapa(self, etapa):
        if not (self._vivo(self.pilula) and self._vivo(self.paginas)):
            return
        # Sem foto, a coluna só tira espaço do palco (que já diz o que fazer)
        self.pilula.setVisible(etapa != ei.SEM_FOTO)
        if etapa == ei.SEM_FOTO:
            self.fechar_ficha()
        self.atualizar_fila()

    def eventFilter(self, objeto, evento):
        if objeto is self.raiz and evento.type() == QEvent.Resize:
            self._ajustar_largura_coluna()
            self.atualizar_fila()
        return False

    # --- Ficha (na coluna da direita) ---

    def ficha_aberta(self):
        return self._vivo(self.paginas) and self.paginas.currentIndex() == PAGINA_FICHA

    def abrir_ficha(self, *_args):
        if self._vivo(self.paginas):
            self.paginas.setCurrentIndex(PAGINA_FICHA)

    def fechar_ficha(self):
        if self._vivo(self.paginas):
            self.paginas.setCurrentIndex(PAGINA_CANDIDATAS)

    def alternar_ficha(self):
        if self.ficha_aberta():
            self.fechar_ficha()
        else:
            self.abrir_ficha()

    def _ao_trocar_pagina(self, indice):
        if not (self._vivo(self.btn_ficha) and self._vivo(self.rolagem_id)):
            return
        ficha = indice == PAGINA_FICHA
        self.btn_ficha.setText("‹  Candidatas" if ficha else "Ficha  ›")
        self.btn_ficha.setToolTip("Voltar às candidatas (I ou Esc)" if ficha else "Abrir a ficha da espécie (I)")
        self._ajustar_largura_coluna()

    def largura_coluna(self):
        if not self.ficha_aberta():
            return LARGURA_COLUNA
        return max(LARGURA_FICHA_MIN, min(LARGURA_FICHA_MAX, int(self.raiz.width() * PROPORCAO_FICHA)))

    def _ajustar_largura_coluna(self):
        if self._vivo(self.pilula):
            self.pilula.setFixedWidth(self.largura_coluna())
        if self._vivo(self.rolagem_id):
            limite = max(ALTURA_IDENTIFICACAO_FICHA, int(self.raiz.height() * PROPORCAO_IDENTIFICACAO_FICHA))
            self.rolagem_id.setMaximumHeight(limite if self.ficha_aberta() else 16777215)

    # --- Fila ---

    def alternar_fila(self):
        self._fila_preferida = not self._fila_visivel()
        self.atualizar_fila()

    def _tem_pasta(self):
        fila = getattr(self.p.fila, "fila", None)
        return bool(getattr(fila, "itens", None)) if fila is not None else False

    def _fila_visivel(self):
        if not self._tem_pasta():
            return False
        if self._fila_preferida is not None:
            return self._fila_preferida
        return self.raiz.width() >= LARGURA_FILA_AUTO

    def atualizar_fila(self, *_args):
        """A fila aparece com pasta aberta; em janela estreita, recolhida no botão "Fila"."""
        if not (self._vivo(self.caixa_fila) and self._vivo(self.btn_fila)):
            return
        visivel = self._fila_visivel()
        self.caixa_fila.setVisible(visivel)
        self.btn_fila.setVisible(self._tem_pasta() and not visivel)

    # --- Outras ações ---

    def alternar_atalhos(self):
        self.lista_atalhos.setVisible(not self.lista_atalhos.isVisible())
        if self.lista_atalhos.isVisible():
            self.lista_atalhos.reposicionar()

    def fechar_sobreposicoes(self):
        if self.lista_atalhos.isVisible():
            self.lista_atalhos.hide()
        elif self.ficha_aberta():
            self.fechar_ficha()
            self.palco.setFocus(Qt.ShortcutFocusReason)

    def navegar(self, passo):
        fila = self.p.fila
        if fila is not None and hasattr(fila, "abrir_vizinha"):
            return fila.abrir_vizinha(passo)
        return False


class LayoutFoco(Layout):
    id = "foco"
    nome = "Foco"
    descricao = "A foto grande no centro; identificação e ficha numa coluna ao lado. Bom para o teclado."
    paineis_extras = ("fila", "cartoes")

    def montar(self, p: Paineis, estado=None) -> QWidget:
        raiz = QWidget()
        raiz.setObjectName("container_rolagem")
        mestre = QVBoxLayout(raiz)
        margem = StyleManager.SPACING_MD
        mestre.setContentsMargins(margem, margem, margem, margem)
        mestre.setSpacing(StyleManager.SPACING_SM)
        mestre.addWidget(p.cabecalho)

        corpo = QHBoxLayout()
        corpo.setSpacing(StyleManager.SPACING_MD)
        mestre.addLayout(corpo, 1)

        # --- Fila à esquerda (só com pasta aberta); recolhida num botão em janela estreita ---
        caixa_fila = QFrame()
        caixa_fila.setObjectName("sobreposicao")  # mesmo fundo de antes
        caixa_fila.setFixedWidth(LARGURA_FILA)
        layout_fila = QVBoxLayout(caixa_fila)
        layout_fila.setContentsMargins(0, 0, 0, 0)
        if p.fila is not None:
            if hasattr(p.fila, "definir_vista"):
                p.fila.definir_vista("lista")
            layout_fila.addWidget(p.fila)
        caixa_fila.hide()
        corpo.addWidget(caixa_fila)
        btn_fila = QPushButton("Fila  ›")
        btn_fila.setObjectName("foco_btn_fila")
        btn_fila.setCursor(Qt.PointingHandCursor)
        btn_fila.setToolTip("Mostrar a fila de fotos (F)")
        btn_fila.hide()
        corpo.addWidget(btn_fila, 0, Qt.AlignTop)

        # --- Palco, com a barra do "? Atalhos" em cima (sem flutuar sobre a foto) ---
        area_palco = QWidget()
        layout_area = QVBoxLayout(area_palco)
        layout_area.setContentsMargins(0, 0, 0, 0)
        layout_area.setSpacing(StyleManager.SPACING_SM)
        barra = QHBoxLayout()
        barra.addStretch()
        btn_atalhos = QPushButton("?  Atalhos")
        btn_atalhos.setCursor(Qt.PointingHandCursor)
        btn_atalhos.setToolTip("Atalhos do teclado (? ou F1)")
        barra.addWidget(btn_atalhos)
        layout_area.addLayout(barra)
        palco = PalcoFoto()
        palco.espelhar(p.foto)
        layout_area.addWidget(palco, 1)
        corpo.addWidget(area_palco, 1)

        lista_atalhos = Sobreposicao(palco, "centro", margem=StyleManager.SPACING_MD)
        lista_atalhos.setObjectName("foco_atalhos")
        layout_lista = QVBoxLayout(lista_atalhos)
        layout_lista.setContentsMargins(StyleManager.SPACING_LG, StyleManager.SPACING_MD,
                                        StyleManager.SPACING_LG, StyleManager.SPACING_MD)
        titulo = QLabel("Atalhos do teclado")
        titulo.setObjectName("foco_atalhos_titulo")
        layout_lista.addWidget(titulo)
        linhas = "".join(f"<tr><td style='padding: 3px 18px 3px 0;'><b>{tecla}</b></td>"
                         f"<td style='padding: 3px 0;'>{texto}</td></tr>" for tecla, texto in ATALHOS)
        tabela = QLabel(f"<table>{linhas}</table>")
        tabela.setTextFormat(Qt.RichText)
        layout_lista.addWidget(tabela)
        layout_lista.addWidget(QLabel("Esc fecha esta lista."))
        lista_atalhos.hide()

        # O card da foto fica guardado fora de vista: o palco já mostra a foto (espelho)
        guarda = QWidget(raiz)
        layout_guarda = QVBoxLayout(guarda)
        layout_guarda.addWidget(p.foto)
        guarda.hide()

        # --- Coluna da direita: identificação + candidatas ou ficha ---
        coluna = QFrame()
        coluna.setObjectName("foco_pilula")
        coluna.setFixedWidth(LARGURA_COLUNA)
        layout_coluna = QVBoxLayout(coluna)
        layout_coluna.setContentsMargins(StyleManager.SPACING_SM, StyleManager.SPACING_SM,
                                         StyleManager.SPACING_SM, StyleManager.SPACING_SM)
        layout_coluna.setSpacing(StyleManager.SPACING_SM)
        rolagem_id = _RolagemNatural(p.identificacao)
        layout_coluna.addWidget(rolagem_id, 0)

        paginas = QStackedWidget()
        paginas.setObjectName("foco_paginas")
        if p.cartoes is not None and hasattr(p.cartoes, "definir_orientacao"):
            p.cartoes.definir_orientacao("vertical")
        paginas.addWidget(coluna_rolavel(p.cartoes, margem=0))  # PAGINA_CANDIDATAS

        ficha = QWidget()
        layout_ficha = QVBoxLayout(ficha)
        layout_ficha.setContentsMargins(0, 0, 0, 0)
        layout_ficha.setSpacing(StyleManager.SPACING_SM)
        lbl_ficha = QLabel("Ficha da espécie")
        lbl_ficha.setObjectName("gaveta_titulo")
        layout_ficha.addWidget(lbl_ficha)
        botoes_ref = QWidget()
        layout_botoes_ref = QVBoxLayout(botoes_ref)
        layout_botoes_ref.setContentsMargins(0, 0, 0, 0)
        layout_botoes_ref.setSpacing(StyleManager.SPACING_SM)
        layout_botoes_ref.addWidget(p.btn_fonte)
        abas = QTabWidget()
        abas.setObjectName("abas_especie")
        abas.addTab(coluna_rolavel(ColunaFotos([p.referencia], botoes_ref), margem=4), "Referência")
        abas.addTab(coluna_rolavel(p.descricao, p.etimologia, p.buscas), "Sobre")
        abas.addTab(coluna_rolavel(p.taxonomia, p.conservacao), "Classificação")
        abas.addTab(coluna_rolavel(p.mapa, p.geo), "Mapa")
        abas.addTab(coluna_rolavel(p.sons), "Sons")
        layout_ficha.addWidget(abas, 1)
        acoes = QHBoxLayout()
        acoes.addWidget(p.btn_nova)
        acoes.addStretch()
        acoes.addWidget(p.btn_publicar)
        layout_ficha.addLayout(acoes)
        paginas.addWidget(ficha)  # PAGINA_FICHA
        layout_coluna.addWidget(paginas, 1)
        # O Lens pesquisa a SUA foto (a do palco): fica fora da aba da referência (revisão de 09/12/2026)
        layout_coluna.addWidget(p.btn_lens)

        btn_ficha = QPushButton("Ficha  ›")
        btn_ficha.setCursor(Qt.PointingHandCursor)
        layout_coluna.addWidget(btn_ficha)
        layout_coluna.addWidget(p.btn_stamps)
        layout_coluna.addWidget(p.btn_gravar)
        corpo.addWidget(coluna)

        controle = _ControleFoco(raiz, p, estado, palco, coluna, paginas, rolagem_id, btn_ficha,
                                 caixa_fila, btn_fila, lista_atalhos, abas)
        btn_ficha.clicked.connect(controle.alternar_ficha)
        btn_fila.clicked.connect(controle.alternar_fila)
        btn_atalhos.clicked.connect(controle.alternar_atalhos)
        if p.fila is not None and hasattr(p.fila, "lista"):
            # A fila aparece quando uma pasta carrega e some quando a lista é esvaziada
            modelo = p.fila.lista.model()
            modelo.rowsInserted.connect(controle.atualizar_fila)
            modelo.rowsRemoved.connect(controle.atualizar_fila)
            modelo.modelReset.connect(controle.atualizar_fila)
        raiz.controle_foco = controle  # para testes
        return raiz

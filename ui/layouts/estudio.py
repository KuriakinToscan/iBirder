#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Layout M1 — Estúdio Fotográfico (v2.0, padrão).

Referência aprovada: docs/mockups/mockup_id_m1_estudio.html.
Palco fotográfico amplo à esquerda com alternância "Foto única" / "Comparar com
referência"; painel editorial à direita com 3 abas (Identificação, Ficha, Local
e Sons); barra inferior fixa com a fila horizontal da pasta e ações de concluir
(Pular / Publicar iBirder Stamps / Gravar na foto). O botão iNaturalist fica
suprimido temporariamente (oculto) preservando o contrato de `Paineis`.
"""

from PySide6.QtCore import QObject, Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.style_manager import StyleManager
from ui.layouts.base import Layout, Paineis, coluna_rolavel, encadear_tab


class _ControleEstudio(QObject):
    """Gerencia o toggle Foto única ↔ Comparar com referência sem lambdas soltos."""

    def __init__(self, btn_unica, btn_comparar, ref_wrap, btn_fonte, parent=None):
        super().__init__(parent)
        self._btn_unica = btn_unica
        self._btn_comparar = btn_comparar
        self._ref_wrap = ref_wrap
        self._btn_fonte = btn_fonte
        self._btn_unica.clicked.connect(self.mostrar_unica)
        self._btn_comparar.clicked.connect(self.mostrar_comparacao)
        self.mostrar_unica()

    def mostrar_unica(self):
        self._btn_unica.setChecked(True)
        self._btn_comparar.setChecked(False)
        self._ref_wrap.setVisible(False)
        self._btn_fonte.setVisible(False)

    def mostrar_comparacao(self):
        self._btn_unica.setChecked(False)
        self._btn_comparar.setChecked(True)
        self._ref_wrap.setVisible(True)
        self._btn_fonte.setVisible(True)


class LayoutEstudio(Layout):
    """Estúdio Fotográfico (M1): palco amplo, inspetor em 3 abas e tira inferior."""

    id = "estudio"
    nome = "Estúdio Fotográfico"
    descricao = "Palco amplo para a foto, inspetor lateral em 3 abas e fila compacta na base."
    paineis_extras = ("fila", "cartoes")

    def montar(self, p: Paineis, estado=None) -> QWidget:
        raiz = QWidget()
        raiz.setObjectName("layout_estudio")
        layout = QVBoxLayout(raiz)
        layout.setContentsMargins(
            StyleManager.SPACING_SM, StyleManager.SPACING_XS,
            StyleManager.SPACING_SM, StyleManager.SPACING_SM,
        )
        layout.setSpacing(StyleManager.SPACING_SM)
        layout.addWidget(p.cabecalho)

        # ---- Área central: Palco fotográfico (esq.) | Inspetor em abas (dir.) ----
        divisor = QSplitter(Qt.Horizontal)
        divisor.setChildrenCollapsible(False)

        palco = QFrame()
        palco.setObjectName("palco_estudio")
        l_palco = QVBoxLayout(palco)
        l_palco.setContentsMargins(8, 8, 8, 8)
        l_palco.setSpacing(StyleManager.SPACING_SM)

        area_fotos = QHBoxLayout()
        area_fotos.setSpacing(StyleManager.SPACING_SM)

        area_fotos.addWidget(p.foto, 1)

        ref_wrap = QWidget()
        l_ref = QVBoxLayout(ref_wrap)
        l_ref.setContentsMargins(0, 0, 0, 0)
        l_ref.setSpacing(4)
        l_ref.addWidget(p.referencia, 1)
        area_fotos.addWidget(ref_wrap, 1)
        l_palco.addLayout(area_fotos, 1)

        # Barra discreta de controle do palco
        barra_palco = QHBoxLayout()
        barra_palco.setSpacing(6)
        barra_palco.addStretch()

        btn_unica = QPushButton("Foto única")
        btn_unica.setCheckable(True)
        btn_unica.setProperty("class", "tab-pill")
        btn_unica.setCursor(Qt.PointingHandCursor)

        btn_comparar = QPushButton("Comparar com referência")
        btn_comparar.setCheckable(True)
        btn_comparar.setProperty("class", "tab-pill")
        btn_comparar.setCursor(Qt.PointingHandCursor)

        barra_palco.addWidget(btn_unica)
        barra_palco.addWidget(btn_comparar)
        barra_palco.addSpacing(8)
        barra_palco.addWidget(p.btn_lens)
        barra_palco.addWidget(p.btn_fonte)
        barra_palco.addStretch()
        l_palco.addLayout(barra_palco)

        divisor.addWidget(palco)

        # Painel direito em 3 abas (Identificação | Ficha | Local e Sons)
        abas = QTabWidget()
        abas.setObjectName("abas_estudio")
        abas.setMinimumWidth(360)
        abas.setMaximumWidth(480)

        aba_id = coluna_rolavel(p.identificacao, p.cartoes, margem=8, espaco=10)
        aba_ficha = coluna_rolavel(p.descricao, p.etimologia, p.taxonomia, p.conservacao, p.buscas,
                                   margem=8, espaco=10)
        aba_local = coluna_rolavel(p.mapa, p.geo, p.sons, margem=8, espaco=10)

        abas.addTab(aba_id, "Identificação")
        abas.addTab(aba_ficha, "Ficha")
        abas.addTab(aba_local, "Local e Sons")
        divisor.addWidget(abas)

        divisor.setStretchFactor(0, 3)
        divisor.setStretchFactor(1, 1)
        divisor.setSizes([840, 420])
        layout.addWidget(divisor, 1)

        # ---- Rodapé fixo: fila horizontal + ações de concluir ----
        rodape = QFrame()
        rodape.setObjectName("rodape_acoes")
        l_rodape = QHBoxLayout(rodape)
        l_rodape.setContentsMargins(StyleManager.SPACING_SM, StyleManager.SPACING_XS,
                                    StyleManager.SPACING_SM, StyleManager.SPACING_XS)
        l_rodape.setSpacing(StyleManager.SPACING_SM)

        p.fila.setMaximumHeight(110)
        if hasattr(p.fila, "definir_vista"):
            p.fila.definir_vista("tira")
        l_rodape.addWidget(p.fila, 1)

        # iNaturalist suprimido temporariamente (mantido no contêiner para preservar contrato)
        p.btn_publicar.setVisible(False)
        l_rodape.addWidget(p.btn_publicar)
        l_rodape.addWidget(p.btn_nova)
        l_rodape.addWidget(p.btn_stamps)
        l_rodape.addWidget(p.btn_gravar)
        layout.addWidget(rodape)

        raiz.controle_estudio = _ControleEstudio(btn_unica, btn_comparar, ref_wrap, p.btn_fonte, parent=raiz)
        raiz.abas_estudio = abas
        encadear_tab(p)
        return raiz

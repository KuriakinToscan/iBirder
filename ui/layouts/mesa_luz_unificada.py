#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Layout M3 — Mesa de Luz Unificada (v2.0).

Referência aprovada: docs/mockups/mockup_id_m3_mesaluz.html.
Estação contínua em 3 colunas via QSplitter: fila vertical retrátil à esquerda,
palco central com comparação Sua foto × Referência (toggle Lado a lado / Foco na
foto) e coluna direita com identificação, candidatas, abas (Ficha | Mapa e Sons)
e ações fixas (Gravar na foto e Publicar iBirder Stamps). O botão iNaturalist
fica suprimido temporariamente (oculto).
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


class _ControleMesaLuzUnificada(QObject):
    """Gerencia o toggle Lado a lado ↔ Foco na foto sem lambdas soltos."""

    def __init__(self, btn_lado, btn_foco, ref_wrap, btn_fonte, parent=None):
        super().__init__(parent)
        self._btn_lado = btn_lado
        self._btn_foco = btn_foco
        self._ref_wrap = ref_wrap
        self._btn_fonte = btn_fonte
        self._btn_lado.clicked.connect(self.modo_lado_a_lado)
        self._btn_foco.clicked.connect(self.modo_foco)
        self.modo_lado_a_lado()

    def modo_lado_a_lado(self):
        self._btn_lado.setChecked(True)
        self._btn_foco.setChecked(False)
        self._ref_wrap.setVisible(True)
        self._btn_fonte.setVisible(True)

    def modo_foco(self):
        self._btn_lado.setChecked(False)
        self._btn_foco.setChecked(True)
        self._ref_wrap.setVisible(False)
        self._btn_fonte.setVisible(False)


class LayoutMesaLuzUnificada(Layout):
    """Mesa de Luz Unificada (M3): produtividade em 3 colunas contínuas."""

    id = "mesa_luz_unificada"
    nome = "Mesa de Luz Unificada"
    descricao = "Fila vertical retrátil, comparação lado a lado e inspetor com ações fixas."
    paineis_extras = ("fila", "cartoes")

    def montar(self, p: Paineis, estado=None) -> QWidget:
        raiz = QWidget()
        raiz.setObjectName("layout_mesa_luz_unificada")
        layout = QVBoxLayout(raiz)
        layout.setContentsMargins(
            StyleManager.SPACING_SM, StyleManager.SPACING_XS,
            StyleManager.SPACING_SM, StyleManager.SPACING_SM,
        )
        layout.setSpacing(StyleManager.SPACING_SM)
        layout.addWidget(p.cabecalho)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(True)

        # ---- Coluna esquerda: Fila vertical retrátil ----
        p.fila.setMinimumWidth(148)
        p.fila.setMaximumWidth(280)
        p.fila.setMaximumHeight(16777215)
        if hasattr(p.fila, "definir_vista"):
            p.fila.definir_vista("lista")
        splitter.addWidget(p.fila)

        # ---- Palco central: Sua foto × Referência ----
        palco = QFrame()
        palco.setObjectName("palco_mesaluz")
        l_palco = QVBoxLayout(palco)
        l_palco.setContentsMargins(8, 8, 8, 8)
        l_palco.setSpacing(StyleManager.SPACING_SM)

        topo_palco = QHBoxLayout()
        topo_palco.addStretch()
        btn_lado = QPushButton("Lado a lado")
        btn_lado.setCheckable(True)
        btn_lado.setProperty("class", "tab-pill")
        btn_lado.setCursor(Qt.PointingHandCursor)

        btn_foco = QPushButton("Foco na foto")
        btn_foco.setCheckable(True)
        btn_foco.setProperty("class", "tab-pill")
        btn_foco.setCursor(Qt.PointingHandCursor)

        topo_palco.addWidget(btn_lado)
        topo_palco.addWidget(btn_foco)
        l_palco.addLayout(topo_palco)

        fotos = QHBoxLayout()
        fotos.setSpacing(StyleManager.SPACING_SM)
        fotos.addWidget(p.foto, 1)

        ref_wrap = QWidget()
        l_ref = QVBoxLayout(ref_wrap)
        l_ref.setContentsMargins(0, 0, 0, 0)
        l_ref.addWidget(p.referencia, 1)
        fotos.addWidget(ref_wrap, 1)
        l_palco.addLayout(fotos, 1)

        barra_img = QHBoxLayout()
        barra_img.setSpacing(8)
        barra_img.addStretch()
        barra_img.addWidget(p.btn_lens)
        barra_img.addWidget(p.btn_fonte)
        barra_img.addStretch()
        l_palco.addLayout(barra_img)
        splitter.addWidget(palco)

        # ---- Coluna direita: Identificação + abas + ações fixas ----
        direita = QFrame()
        direita.setObjectName("inspetor_mesaluz")
        direita.setMinimumWidth(360)
        l_dir = QVBoxLayout(direita)
        l_dir.setContentsMargins(8, 8, 8, 8)
        l_dir.setSpacing(StyleManager.SPACING_SM)

        l_dir.addWidget(p.identificacao)
        l_dir.addWidget(p.cartoes)

        abas = QTabWidget()
        abas.setObjectName("abas_mesaluz")
        abas.addTab(
            coluna_rolavel(p.conservacao, p.geo, p.descricao, margem=6, espaco=8),
            "Resumo & Status",
        )
        abas.addTab(
            coluna_rolavel(p.etimologia, p.taxonomia, p.buscas, margem=6, espaco=8),
            "Ficha completa",
        )
        abas.addTab(
            coluna_rolavel(p.mapa, p.sons, margem=6, espaco=8),
            "Mapa e Sons",
        )
        l_dir.addWidget(abas, 1)

        # Rodapé fixo da coluna direita
        l_dir.addWidget(p.btn_gravar)
        l_dir.addWidget(p.btn_stamps)
        l_dir.addWidget(p.btn_nova)
        p.btn_publicar.setVisible(False)
        l_dir.addWidget(p.btn_publicar)
        splitter.addWidget(direita)

        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 1)
        splitter.setSizes([180, 700, 396])
        layout.addWidget(splitter, 1)

        raiz.controle_mesaluz = _ControleMesaLuzUnificada(
            btn_lado, btn_foco, ref_wrap, p.btn_fonte, parent=raiz
        )
        encadear_tab(p)
        return raiz

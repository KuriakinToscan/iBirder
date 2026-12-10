#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Layout "Painel completo": a tela de sempre do iBirder (até a v1.3), com tudo visível
numa grade de 3 colunas e rolagem vertical.

    Imagem pesquisada | Imagem referência | Identificação, etimologia, taxonomia
    Google Lens       | Abrir fonte       | WikiAves  eBird  Google
    Descrição da espécie (2 colunas)      | Conservação
    Nova identificação (2 colunas)        | Gravar dados na fotografia
    Mapa (2 colunas)                      | Dados geográficos, vocalizações
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from core.style_manager import StyleManager
from ui.layouts.base import Layout, Paineis, barra_acoes


def _titulo(texto):
    rotulo = QLabel(texto)
    rotulo.setProperty("class", "lbl-titulo-sessao")
    return rotulo


def _coluna(*widgets):
    """
    Painéis empilhados sem margem (ficam colados na mesma célula da grade). A sobra de
    altura da célula fica embaixo: os cards não esticam com o conteúdo boiando no meio.
    """
    coluna = QWidget()
    layout = QVBoxLayout(coluna)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(StyleManager.SPACING_MD)
    for widget in widgets:
        layout.addWidget(widget)
    layout.addStretch()
    return coluna


class LayoutCompleto(Layout):
    id = "completo"
    nome = "Painel completo"
    descricao = "A tela de sempre: tudo visível numa grade de três colunas, com rolagem."

    def montar(self, p: Paineis, estado=None) -> QWidget:
        # Fundo da área de rolagem vem do tema (QScrollArea#area_rolagem)
        rolagem = QScrollArea()
        rolagem.setObjectName("area_rolagem")
        rolagem.setWidgetResizable(True)

        conteudo = QWidget()
        conteudo.setObjectName("container_rolagem")
        rolagem.setWidget(conteudo)

        mestre = QVBoxLayout(conteudo)
        margem = StyleManager.SPACING_MD
        mestre.setContentsMargins(margem, margem, margem, margem)
        mestre.setSpacing(StyleManager.SPACING_SM)

        grade = QGridLayout()
        grade.setSpacing(15)
        for coluna in range(3):  # colunas simétricas
            grade.setColumnStretch(coluna, 1)

        grade.addWidget(_titulo("Sua foto"), 0, 0)
        grade.addWidget(_titulo("Referência"), 0, 1)
        grade.addWidget(_titulo("Identificação"), 0, 2)

        # Fotos (quadradas) no topo da célula, quando a coluna da direita for mais alta
        grade.addWidget(p.foto, 1, 0, Qt.AlignTop)
        grade.addWidget(p.referencia, 1, 1, Qt.AlignTop)
        grade.addWidget(_coluna(p.identificacao, p.etimologia, p.taxonomia), 1, 2)

        grade.addWidget(p.btn_lens, 2, 0)
        grade.addWidget(p.btn_fonte, 2, 1)
        grade.addWidget(p.buscas, 2, 2)

        # Ao topo da linha: a conservação costuma ser mais alta que a descrição
        grade.addWidget(p.descricao, 3, 0, 1, 2, Qt.AlignTop)
        grade.addWidget(p.conservacao, 3, 2, Qt.AlignTop)

        grade.addWidget(p.mapa, 4, 0, 2, 2)
        grade.addWidget(_coluna(p.geo, p.sons), 4, 2, 2, 1)

        mestre.addLayout(grade)
        mestre.addStretch()

        # Ações fora da rolagem (revisão de 09/12/2026: o Gravar ficava abaixo da dobra)
        raiz = QWidget()
        raiz.setObjectName("container_rolagem")
        layout_raiz = QVBoxLayout(raiz)
        layout_raiz.setContentsMargins(0, 0, 0, 0)
        layout_raiz.setSpacing(0)
        topo = QWidget()
        layout_topo = QVBoxLayout(topo)
        layout_topo.setContentsMargins(margem, margem, margem, 0)
        layout_topo.addWidget(p.cabecalho)
        layout_raiz.addWidget(topo)
        layout_raiz.addWidget(rolagem, 1)
        rodape = QWidget()
        layout_rodape = barra_acoes(p)
        layout_rodape.setContentsMargins(margem, StyleManager.SPACING_SM, margem, margem)
        rodape.setLayout(layout_rodape)
        layout_raiz.addWidget(rodape)
        return raiz

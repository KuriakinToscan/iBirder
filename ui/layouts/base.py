#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Base dos layouts da janela principal (v1.4).

A janela cria os painéis uma vez (cards de foto, identificação, taxonomia, mapa...) e
toda a lógica continua falando com eles. Um layout só decide ONDE cada painel fica:
`montar()` devolve o widget central com os painéis encaixados. Trocar de layout é
montar outro widget com os mesmos painéis, sem perder o que já está na tela.
"""

from dataclasses import dataclass, fields

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget


@dataclass
class Paineis:
    """Os blocos da janela principal que todo layout arruma."""
    cabecalho: QWidget        # logo, slogan e botões (recarregar, ajuda, configurações)
    foto: QWidget             # card da foto pesquisada (arrastar/clicar)
    referencia: QWidget       # card da imagem de referência
    identificacao: QWidget    # nome científico, certeza, candidatas, nomes comum e inglês
    etimologia: QWidget
    taxonomia: QWidget
    conservacao: QWidget
    descricao: QWidget        # descrição da espécie (WikiAves)
    btn_lens: QWidget         # Pesquisar com Google Lens
    btn_fonte: QWidget        # Abrir fonte da imagem de referência
    buscas: QWidget           # WikiAves, eBird, Google
    btn_nova: QWidget         # Nova identificação
    btn_gravar: QWidget       # Gravar dados na fotografia (ação principal)
    btn_publicar: QWidget     # Publicar no iNaturalist (issue #9)
    btn_stamps: QWidget       # Publicar no iBirder Stamps
    mapa: QWidget             # localização geográfica (Leaflet)
    geo: QWidget              # dados geográficos
    sons: QWidget             # vocalizações
    fila: QWidget = None      # fila de fotos da pasta (Trilha, Mesa de luz, Foco; ver PAINEIS_EXTRAS)
    cartoes: QWidget = None   # cartões das espécies candidatas (Cartões de escolha, Trilha)

    def todos(self):
        return [getattr(self, f.name) for f in fields(self) if getattr(self, f.name) is not None]


# Painéis que só alguns layouts posicionam (os demais são de todos). Quem não usa um deles
# não o mostra; a janela o guarda escondido até um layout que o use (Layout.paineis_extras).
PAINEIS_EXTRAS = ("fila", "cartoes")


class Layout:
    """Um jeito de arrumar os painéis. Subclasses definem id, nome, descrição e montar()."""
    id = ""
    nome = ""
    descricao = ""
    paineis_extras = ()  # quais de PAINEIS_EXTRAS este layout posiciona

    def montar(self, paineis: Paineis, estado=None) -> QWidget:
        """
        Cria o widget central com todos os painéis (cada um usado uma única vez; dos
        PAINEIS_EXTRAS, só os de `paineis_extras`).
        `estado` (EstadoIdentificacao, opcional) serve aos layouts que mudam conforme a etapa.
        """
        raise NotImplementedError


# Folga mínima entre "Nova identificação" e as ações de concluir (revisão dos layouts, 09/12/2026)
FOLGA_NOVA = 24


def barra_acoes(p, *meio):
    """
    Barra de ações no padrão da Ficha (fora de qualquer rolagem): "Nova identificação" à esquerda,
    `meio` (ex.: as buscas) depois de uma folga, e Publicar | Stamps | Gravar à direita.
    """
    barra = QHBoxLayout()
    barra.setSpacing(8)
    barra.addWidget(p.btn_nova)
    barra.addSpacing(FOLGA_NOVA)
    for widget in meio:
        barra.addWidget(widget)
    barra.addStretch()
    barra.addWidget(p.btn_publicar)
    barra.addWidget(p.btn_stamps)
    barra.addWidget(p.btn_gravar)
    return barra


def encadear_tab(p):
    """
    Ordem do Tab pela tarefa, igual em todos os layouts (revisão dos layouts de 09/12/2026):
    cabeçalho, fila, sua foto, referência, identificação e candidatas, ficha, e por fim as ações
    (Nova identificação, Publicar, Stamps, Gravar). Sem isso o Tab seguia a ordem de criação dos painéis.
    """
    ordem = [p.cabecalho, p.fila, p.foto, p.btn_lens, p.referencia, p.btn_fonte, p.identificacao,
             p.cartoes, p.buscas, p.descricao, p.etimologia, p.taxonomia, p.conservacao, p.mapa,
             p.geo, p.sons, p.btn_nova, p.btn_publicar, p.btn_stamps, p.btn_gravar]
    focaveis, vistos = [], set()
    for painel in ordem:
        if painel is None:
            continue
        for widget in [painel, *painel.findChildren(QWidget)]:
            if widget.focusPolicy() & Qt.TabFocus and id(widget) not in vistos:
                vistos.add(id(widget))
                focaveis.append(widget)
    for anterior, seguinte in zip(focaveis, focaveis[1:]):
        if anterior.window() is seguinte.window():
            QWidget.setTabOrder(anterior, seguinte)


def coluna_rolavel(*widgets, margem=8, espaco=12):
    """
    Coluna de painéis com rolagem própria, para layouts em que a janela não rola
    (Ficha compacta e layouts da v1.6). O fundo vem do tema (#area_rolagem).
    """
    rolagem = QScrollArea()
    rolagem.setObjectName("area_rolagem")
    rolagem.setWidgetResizable(True)
    rolagem.setFrameShape(QFrame.NoFrame)
    rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # só rola na vertical
    conteudo = QWidget()
    conteudo.setObjectName("container_rolagem")
    layout = QVBoxLayout(conteudo)
    layout.setContentsMargins(margem, margem, margem, margem)
    layout.setSpacing(espaco)
    for widget in widgets:
        layout.addWidget(widget)
    layout.addStretch()
    rolagem.setWidget(conteudo)
    return rolagem

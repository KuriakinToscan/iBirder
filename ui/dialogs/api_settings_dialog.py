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

"""Janela de Configurações do iBirder no visual v2.0."""

from __future__ import annotations

import logging
from pathlib import Path

import requests
from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.config import LAYOUTS_RENOMEADOS, carregar_config, salvar_config
from core.paths import APP_DIR
from core.style_manager import StyleManager
from core.temas import NOMES_MODO, PALETAS, PREFERENCIAS_MODO, TEMA_PADRAO, normalizar_preferencia_modo
from ui.layouts import LAYOUT_PADRAO, LAYOUTS
from ui.widgets.componentes_layout import definir_animacoes
from ui.widgets.painel_conta_stamps import PainelContaStamps

LARGURA_MINIATURA_LAYOUT = 196
ALTURA_MINIATURA_LAYOUT = 122

QSS_CONFIG = """
    QDialog#dialogo_config {
        background-color: var(--fundo);
    }
    QFrame#cfg_topo {
        background-color: var(--superficie);
        border-bottom: 1px solid var(--borda);
    }
    QFrame#cfg_divisor_topo {
        background-color: var(--borda);
        border: none;
    }
    QLabel#cfg_titulo_topo {
        font-size: 16px;
        font-weight: 700;
        color: var(--texto);
        border: none;
    }
    QLabel#cfg_subtitulo_topo {
        font-size: 12px;
        color: var(--texto_suave);
        border: none;
    }
    QLabel#cfg_pill_previa {
        font-size: 12px;
        font-weight: 600;
        color: var(--link);
        background-color: var(--selecao);
        border: 1px solid var(--destaque);
        border-radius: 12px;
        padding: 3px 10px;
    }
    QFrame#cfg_sidebar {
        background-color: var(--superficie);
        border-right: 1px solid var(--borda);
    }
    QLabel#cfg_nav_rotulo {
        font-size: 12px;
        font-weight: 700;
        color: var(--texto_suave);
        padding: 6px 10px 4px 10px;
        border: none;
    }
    QPushButton#cfg_nav_item {
        background-color: transparent;
        border: none;
        border-left: 3px solid transparent;
        border-radius: 8px;
        color: var(--texto_secundario);
        font-size: 13px;
        font-weight: 500;
        padding: 9px 12px;
        text-align: left;
    }
    QPushButton#cfg_nav_item:hover {
        background-color: var(--superficie_alt);
        color: var(--texto);
    }
    QPushButton#cfg_nav_item[ativo="true"] {
        background-color: var(--selecao);
        border-left: 3px solid var(--destaque);
        color: var(--texto);
        font-weight: 600;
    }
    QFrame#cfg_sidebar_nota {
        background-color: var(--superficie_alt);
        border: 1px solid var(--borda_suave);
        border-radius: 10px;
    }
    QLabel#cfg_sidebar_nota_txt {
        font-size: 12px;
        color: var(--texto_secundario);
        border: none;
    }
    QLabel#cfg_secao_titulo {
        font-size: 20px;
        font-weight: 700;
        color: var(--texto);
        border: none;
    }
    QLabel#cfg_secao_desc {
        font-size: 13px;
        color: var(--texto_secundario);
        border: none;
    }
    QFrame#cfg_card {
        background-color: var(--superficie);
        border: 1px solid var(--borda);
        border-radius: 12px;
    }
    QLabel#cfg_card_titulo {
        font-size: 13px;
        font-weight: 700;
        color: var(--titulo_sessao);
        border: none;
    }
    QLabel#cfg_card_desc {
        font-size: 12px;
        color: var(--texto_secundario);
        border: none;
    }
    QFrame#cfg_separador {
        background-color: var(--borda_suave);
        border: none;
    }
    QFrame#cfg_segmentado {
        background-color: var(--superficie_alt);
        border: 1px solid var(--borda_controle);
        border-radius: 10px;
    }
    QPushButton#cfg_seg_btn {
        background-color: transparent;
        border: none;
        border-radius: 7px;
        color: var(--texto_secundario);
        font-size: 13px;
        font-weight: 600;
        padding: 6px 14px;
    }
    QPushButton#cfg_seg_btn:hover {
        color: var(--texto);
    }
    QPushButton#cfg_seg_btn:checked {
        background-color: var(--destaque);
        color: var(--texto_destaque);
    }
    QFrame#cartao_layout {
        background-color: var(--superficie_alt);
        border: 2px solid var(--borda);
        border-radius: 10px;
    }
    QFrame#cartao_layout:hover {
        border: 2px solid var(--borda_controle);
    }
    QFrame#cartao_layout[selecionado="true"] {
        background-color: var(--selecao);
        border: 2px solid var(--destaque);
    }
    QLabel#cfg_badge_padrao {
        font-size: 12px;
        font-weight: 700;
        color: var(--texto_destaque);
        background-color: var(--destaque);
        border-radius: 8px;
        padding: 1px 7px;
    }
    QLabel#cfg_layout_desc {
        font-size: 12px;
        color: var(--texto_secundario);
        border: none;
    }
    QFrame#cfg_banner_chaves {
        border-radius: 10px;
        border: 1px solid var(--borda);
        background-color: var(--superficie_alt);
    }
    QFrame#cfg_banner_chaves[estado="ok"] {
        background-color: var(--sucesso_fundo);
        border: 1px solid var(--destaque);
    }
    QFrame#cfg_banner_chaves[estado="aviso"] {
        background-color: var(--alerta_fundo);
        border: 1px solid var(--alerta_borda);
    }
    QFrame#cfg_banner_chaves[estado="erro"] {
        background-color: var(--erro_fundo);
        border: 1px solid var(--erro_texto);
    }
    QLabel#cfg_banner_texto {
        font-size: 13px;
        color: var(--texto);
        border: none;
    }
    QLabel#cfg_banner_texto[estado="ok"] {
        color: var(--sucesso_texto);
    }
    QLabel#cfg_banner_texto[estado="aviso"] {
        color: var(--alerta_texto);
    }
    QLabel#cfg_banner_texto[estado="erro"] {
        color: var(--erro_texto);
    }
    QPushButton#cfg_btn_ghost {
        background-color: transparent;
        border: 1px solid var(--borda_controle);
        border-radius: 8px;
        color: var(--texto);
        font-size: 12px;
        font-weight: 500;
        padding: 6px 12px;
    }
    QPushButton#cfg_btn_ghost:hover {
        background-color: var(--superficie_alt);
    }
    QPushButton#cfg_btn_secundario {
        background-color: var(--superficie_alt);
        border: 1px solid var(--borda_controle);
        border-radius: 8px;
        color: var(--texto);
        font-size: 12px;
        font-weight: 600;
        padding: 6px 14px;
    }
    QPushButton#cfg_btn_secundario:hover {
        background-color: var(--hover);
    }
    QFrame#cfg_rodape {
        background-color: var(--superficie);
        border-top: 1px solid var(--borda);
    }
    QLabel#cfg_rodape_nota {
        font-size: 12px;
        color: var(--texto_suave);
        border: none;
    }
    QScrollArea#area_rolagem, QWidget#container_rolagem {
        background-color: transparent;
        border: none;
    }
"""


class _PilhaSecoes(QStackedWidget):
    """Pilha de seções com API compatível com QTabWidget usada nos testes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._titulos: list[str] = []

    def adicionar_secao(self, widget: QWidget, titulo: str) -> int:
        self._titulos.append(titulo)
        return self.addWidget(widget)

    def tabText(self, indice: int) -> str:  # noqa: N802 (API Qt)
        return self._titulos[indice] if 0 <= indice < len(self._titulos) else ""


class CartaoLayout(QFrame):
    """Cartão selecionável com miniatura de um dos 3 layouts v2.0."""

    def __init__(self, id_layout: str, nome: str, descricao: str, padrao: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("cartao_layout")
        self.setToolTip(descricao)
        self.setCursor(Qt.PointingHandCursor)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        self.miniatura = QLabel()
        self.miniatura.setMinimumSize(LARGURA_MINIATURA_LAYOUT, ALTURA_MINIATURA_LAYOUT)
        self.miniatura.setScaledContents(True)
        caminho = APP_DIR / "assets" / "layouts" / f"{id_layout}.png"
        if caminho.exists():
            self.miniatura.setPixmap(QPixmap(str(caminho)))
        lay.addWidget(self.miniatura)

        linha_nome = QHBoxLayout()
        linha_nome.setSpacing(6)
        self.botao = QRadioButton(nome)
        self.botao.setToolTip(descricao)
        self.botao.setCursor(Qt.PointingHandCursor)
        linha_nome.addWidget(self.botao)
        linha_nome.addStretch(1)
        if padrao:
            badge = QLabel("Padrão")
            badge.setObjectName("cfg_badge_padrao")
            linha_nome.addWidget(badge)
        lay.addLayout(linha_nome)

        lbl_desc = QLabel(descricao)
        lbl_desc.setObjectName("cfg_layout_desc")
        lbl_desc.setWordWrap(True)
        lay.addWidget(lbl_desc)

        self.botao.toggled.connect(self._marcar)

    def mousePressEvent(self, evento):  # noqa: N802 (API Qt)
        if self.botao.isEnabled():
            self.botao.setChecked(True)
        super().mousePressEvent(evento)

    def _marcar(self, marcado: bool):
        self.setProperty("selecionado", "true" if marcado else "false")
        self.style().unpolish(self)
        self.style().polish(self)


def _criar_card(titulo: str | None = None) -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setObjectName("cfg_card")
    lay = QVBoxLayout(card)
    lay.setContentsMargins(18, 15, 18, 15)
    lay.setSpacing(10)
    if titulo:
        lbl = QLabel(titulo)
        lbl.setObjectName("cfg_card_titulo")
        lay.addWidget(lbl)
    return card, lay


def _criar_cabecalho_secao(titulo: str, descricao: str) -> QWidget:
    bloco = QWidget()
    lay = QVBoxLayout(bloco)
    lay.setContentsMargins(0, 0, 0, 4)
    lay.setSpacing(3)
    lbl_t = QLabel(titulo)
    lbl_t.setObjectName("cfg_secao_titulo")
    lbl_d = QLabel(descricao)
    lbl_d.setObjectName("cfg_secao_desc")
    lbl_d.setWordWrap(True)
    lay.addWidget(lbl_t)
    lay.addWidget(lbl_d)
    return bloco


def _envolver_rolagem(conteudo: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setObjectName("area_rolagem")
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.NoFrame)
    conteudo.setObjectName("container_rolagem")
    area.setWidget(conteudo)
    return area


class APISettingsDialog(QDialog):
    """Configurações do iBirder v2.0 com navegação lateral e prévia ao vivo."""

    def __init__(self, parent=None, aba_inicial=0):
        super().__init__(parent)
        self.setObjectName("dialogo_config")
        self.setWindowTitle("Configurações")
        self.resize(1040, 680)
        self.setMinimumSize(880, 560)
        self._aba_inicial = aba_inicial

        self.config = carregar_config()
        # Paleta mantida internamente por compatibilidade com config.json antigo (sem seletor na UI v2.0)
        self._tema_salvo = self.config.get("tema") if self.config.get("tema") in PALETAS else TEMA_PADRAO
        self._modo_salvo = normalizar_preferencia_modo(self.config.get("modo"))
        self._layout_salvo = self.config.get("layout") or LAYOUT_PADRAO
        self._botoes_nav: list[QPushButton] = []

        self.init_ui()
        StyleManager.estilizar(self, QSS_CONFIG)
        StyleManager.setup_window_theme(self)
        StyleManager.sinal_tema_alterado().connect(self._ao_mudar_tema)
        self.destroyed.connect(self._desconectar_tema)
        self.load_data()

    def _desconectar_tema(self):
        try:
            StyleManager.sinal_tema_alterado().disconnect(self._ao_mudar_tema)
        except (RuntimeError, TypeError):
            pass

    def init_ui(self):
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        # Cabeçalho
        topo = QFrame()
        topo.setObjectName("cfg_topo")
        topo.setFixedHeight(60)
        lay_topo = QHBoxLayout(topo)
        lay_topo.setContentsMargins(20, 0, 20, 0)
        lay_topo.setSpacing(12)

        self.lbl_logo = QLabel()
        self._atualizar_logo()
        lay_topo.addWidget(self.lbl_logo)

        div = QFrame()
        div.setObjectName("cfg_divisor_topo")
        div.setFixedSize(1, 24)
        lay_topo.addWidget(div)

        col_tit = QVBoxLayout()
        col_tit.setSpacing(0)
        lbl_t = QLabel("Configurações")
        lbl_t.setObjectName("cfg_titulo_topo")
        lbl_s = QLabel("Preferências locais, aparência, nuvem e álbum iBirder Stamps")
        lbl_s.setObjectName("cfg_subtitulo_topo")
        col_tit.addWidget(lbl_t)
        col_tit.addWidget(lbl_s)
        lay_topo.addLayout(col_tit)

        lay_topo.addStretch(1)

        pill = QLabel("Prévia em tempo real")
        pill.setObjectName("cfg_pill_previa")
        lay_topo.addWidget(pill)

        self.btn_tema_topo = QPushButton()
        self.btn_tema_topo.setObjectName("cfg_btn_ghost")
        self.btn_tema_topo.setCursor(Qt.PointingHandCursor)
        self.btn_tema_topo.clicked.connect(self._alternar_tema_rapido)
        self._atualizar_botao_tema_topo()
        lay_topo.addWidget(self.btn_tema_topo)
        raiz.addWidget(topo)

        # Corpo: sidebar + pilha
        corpo = QWidget()
        lay_corpo = QHBoxLayout(corpo)
        lay_corpo.setContentsMargins(0, 0, 0, 0)
        lay_corpo.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("cfg_sidebar")
        sidebar.setFixedWidth(224)
        lay_side = QVBoxLayout(sidebar)
        lay_side.setContentsMargins(12, 14, 12, 14)
        lay_side.setSpacing(4)

        lbl_nav = QLabel("Preferências")
        lbl_nav.setObjectName("cfg_nav_rotulo")
        lay_side.addWidget(lbl_nav)

        self.abas = _PilhaSecoes()
        secoes = (
            ("Aparência", self._criar_secao_aparencia()),
            ("Identificação", self._criar_secao_identificacao()),
            ("Integrações em nuvem", self._criar_secao_nuvem()),
            ("iBirder Stamps", self._criar_secao_stamps()),
        )
        for idx, (titulo, widget) in enumerate(secoes):
            self.abas.adicionar_secao(widget, titulo)
            btn = QPushButton(titulo)
            btn.setObjectName("cfg_nav_item")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, i=idx: self.abas.setCurrentIndex(i))
            self._botoes_nav.append(btn)
            lay_side.addWidget(btn)

        lay_side.addStretch(1)

        nota = QFrame()
        nota.setObjectName("cfg_sidebar_nota")
        lay_nota = QVBoxLayout(nota)
        lay_nota.setContentsMargins(12, 10, 12, 10)
        lbl_nota = QLabel("Alterações de modo e layout aparecem na hora. Clique em Cancelar para desfazer tudo.")
        lbl_nota.setObjectName("cfg_sidebar_nota_txt")
        lbl_nota.setWordWrap(True)
        lay_nota.addWidget(lbl_nota)
        lay_side.addWidget(nota)

        lay_corpo.addWidget(sidebar)
        lay_corpo.addWidget(self.abas, 1)
        raiz.addWidget(corpo, 1)

        # Rodapé fixo
        rodape = QFrame()
        rodape.setObjectName("cfg_rodape")
        rodape.setFixedHeight(62)
        lay_rod = QHBoxLayout(rodape)
        lay_rod.setContentsMargins(20, 0, 20, 0)
        lay_rod.setSpacing(10)

        lbl_rod = QLabel("Modo e layout são aplicados na hora, sem reiniciar o iBirder.")
        lbl_rod.setObjectName("cfg_rodape_nota")
        lay_rod.addWidget(lbl_rod)
        lay_rod.addStretch(1)

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.setObjectName("cfg_btn_ghost")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.clicked.connect(self.reject)
        lay_rod.addWidget(self.btn_cancel)

        self.btn_save = QPushButton("Salvar configurações")
        self.btn_save.setProperty("class", "primario")
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_settings)
        lay_rod.addWidget(self.btn_save)
        raiz.addWidget(rodape)

        self.abas.currentChanged.connect(self._ao_trocar_secao)
        indice_inicial = self._resolver_aba_inicial(self._aba_inicial)
        self.abas.setCurrentIndex(indice_inicial)
        self._ao_trocar_secao(indice_inicial)

    def _resolver_aba_inicial(self, aba) -> int:
        if aba == "stamps":
            return 3
        if aba == "nuvem":
            return 2
        if aba == "identificacao":
            return 1
        if isinstance(aba, int) and 0 <= aba < self.abas.count():
            return aba
        return 0

    def _criar_secao_aparencia(self) -> QScrollArea:
        cont = QWidget()
        lay = QVBoxLayout(cont)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(14)

        lay.addWidget(_criar_cabecalho_secao(
            "Aparência",
            "Escolha o modo de cor e o layout da tela de identificação.",
        ))

        # Card Modo
        card_modo, lay_modo = _criar_card()
        linha_modo = QHBoxLayout()
        linha_modo.setSpacing(12)
        col_txt = QVBoxLayout()
        col_txt.setSpacing(2)
        lbl_m = QLabel("Modo de cor")
        lbl_m.setObjectName("cfg_card_titulo")
        lbl_md = QLabel("O modo escuro suavizado é o padrão da v2.0.")
        lbl_md.setObjectName("cfg_card_desc")
        col_txt.addWidget(lbl_m)
        col_txt.addWidget(lbl_md)
        linha_modo.addLayout(col_txt, 1)

        seg = QFrame()
        seg.setObjectName("cfg_segmentado")
        lay_seg = QHBoxLayout(seg)
        lay_seg.setContentsMargins(3, 3, 3, 3)
        lay_seg.setSpacing(3)
        self.grupo_botoes_modo = QButtonGroup(self)
        self.grupo_botoes_modo.setExclusive(True)
        self.botoes_modo: dict[str, QPushButton] = {}
        for modo in PREFERENCIAS_MODO:
            btn = QPushButton(NOMES_MODO[modo])
            btn.setObjectName("cfg_seg_btn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.toggled.connect(lambda marcado: marcado and self._previa_tema())
            self.grupo_botoes_modo.addButton(btn)
            self.botoes_modo[modo] = btn
            lay_seg.addWidget(btn)
        linha_modo.addWidget(seg)
        lay_modo.addLayout(linha_modo)
        lay.addWidget(card_modo)

        # Card Layouts v2.0 (sem seletor de paleta de cores)
        card_lay, lay_card = _criar_card("Layout da tela de identificação")
        grade = QGridLayout()
        grade.setSpacing(12)
        self.grupo_botoes_layout = QButtonGroup(self)
        self.botoes_layout: dict[str, QRadioButton] = {}
        for pos, item in enumerate(LAYOUTS.values()):
            cartao = CartaoLayout(
                item.id,
                item.nome,
                item.descricao,
                padrao=(item.id == LAYOUT_PADRAO),
            )
            self.grupo_botoes_layout.addButton(cartao.botao)
            cartao.botao.toggled.connect(lambda marcado, lid=item.id: marcado and self._previa_layout(lid))
            self.botoes_layout[item.id] = cartao.botao
            grade.addWidget(cartao, 0, pos)
            grade.setColumnStretch(pos, 1)
        lay_card.addLayout(grade)
        lay.addWidget(card_lay)

        # Card Animações
        card_anim, lay_anim = _criar_card()
        self.chk_animacoes = QCheckBox("Animações nas transições")
        self.chk_animacoes.setToolTip(
            "Desmarque se o app ficar lento no seu computador ou se preferir menos movimento na tela."
        )
        lbl_anim = QLabel("Desmarque se o app ficar lento no seu computador ou se preferir menos movimento na tela.")
        lbl_anim.setObjectName("cfg_card_desc")
        lbl_anim.setWordWrap(True)
        lay_anim.addWidget(self.chk_animacoes)
        lay_anim.addWidget(lbl_anim)
        lay.addWidget(card_anim)

        lay.addStretch(1)
        return _envolver_rolagem(cont)

    def _criar_secao_identificacao(self) -> QScrollArea:
        cont = QWidget()
        lay = QVBoxLayout(cont)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(14)

        lay.addWidget(_criar_cabecalho_secao(
            "Identificação",
            "Ajuste como a IA local escolhe as espécies e aprende com as fotos que você confirma.",
        ))

        card_ia, lay_ia = _criar_card("IA local e abrangência geográfica")
        self.chk_sem_gps_brasil = QCheckBox("Fotos sem GPS: considerar só aves do Brasil")
        self.chk_sem_gps_brasil.setToolTip(
            "A IA local acerta mais quando considera só as aves com registro no Brasil.\n"
            "Desmarque se você fotografa fora do Brasil sem GPS.\n"
            "Fotos com GPS seguem a localização da imagem."
        )
        lbl_ia = QLabel(
            "Considera as cerca de 1.759 aves registradas no país, o que melhora os acertos. "
            "Desmarque se você fotografa fora do Brasil sem GPS (passa a usar as 11.168 espécies). "
            "Fotos com GPS seguem a localização da imagem."
        )
        lbl_ia.setObjectName("cfg_card_desc")
        lbl_ia.setWordWrap(True)
        lay_ia.addWidget(self.chk_sem_gps_brasil)
        lay_ia.addWidget(lbl_ia)
        lay.addWidget(card_ia)

        card_mem, lay_mem = _criar_card("Memória da IA local")
        self.chk_memoria = QCheckBox("Aprender com as fotos que eu gravar")
        lbl_mem_d = QLabel(
            "Salva só neste computador uma referência das espécies confirmadas para ajudar em fotos parecidas depois. "
            "Nada vai para a internet."
        )
        lbl_mem_d.setObjectName("cfg_card_desc")
        lbl_mem_d.setWordWrap(True)
        lay_mem.addWidget(self.chk_memoria)
        lay_mem.addWidget(lbl_mem_d)

        sep = QFrame()
        sep.setObjectName("cfg_separador")
        sep.setFixedHeight(1)
        lay_mem.addWidget(sep)

        linha_mem = QHBoxLayout()
        self.lbl_memoria = QLabel()
        self.lbl_memoria.setObjectName("cfg_card_desc")
        self.lbl_memoria.setWordWrap(True)
        linha_mem.addWidget(self.lbl_memoria, 1)
        self.btn_zerar_memoria = QPushButton("Zerar memória")
        self.btn_zerar_memoria.setObjectName("cfg_btn_secundario")
        self.btn_zerar_memoria.setCursor(Qt.PointingHandCursor)
        self.btn_zerar_memoria.setToolTip("Apaga tudo o que a IA aprendeu com as suas fotos (as fotos não mudam).")
        self.btn_zerar_memoria.clicked.connect(self._zerar_memoria)
        linha_mem.addWidget(self.btn_zerar_memoria)
        lay_mem.addLayout(linha_mem)
        lay.addWidget(card_mem)

        card_att, lay_att = _criar_card("Atualizações do aplicativo")
        self.chk_atualizacoes = QCheckBox("Avisar quando houver nova versão do iBirder")
        lbl_att = QLabel("Verifica uma vez por dia no GitHub, enviando apenas o número da versão em uso.")
        lbl_att.setObjectName("cfg_card_desc")
        lbl_att.setWordWrap(True)
        lay_att.addWidget(self.chk_atualizacoes)
        lay_att.addWidget(lbl_att)
        lay.addWidget(card_att)

        lay.addStretch(1)
        return _envolver_rolagem(cont)

    def _criar_secao_nuvem(self) -> QScrollArea:
        cont = QWidget()
        lay = QVBoxLayout(cont)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(14)

        lay.addWidget(_criar_cabecalho_secao(
            "Integrações em nuvem",
            "Opcional. Com uma chave configurada, o iBirder confirma toda identificação usando uma cópia reduzida da foto (até 1024 px, sem metadados).",
        ))

        card, lay_card = _criar_card()
        linha_topo = QHBoxLayout()
        lbl_ct = QLabel("Chaves pessoais de confirmação")
        lbl_ct.setObjectName("cfg_card_titulo")
        linha_topo.addWidget(lbl_ct)
        linha_topo.addStretch(1)
        self.lbl_help = QLabel()
        StyleManager.definir_texto(
            self.lbl_help,
            '<a href="#help" style="color: var(--link);">Como obter essas chaves? (abrir na Ajuda)</a>',
        )
        self.lbl_help.linkActivated.connect(self._show_help)
        linha_topo.addWidget(self.lbl_help)
        lay_card.addLayout(linha_topo)

        grade = QGridLayout()
        grade.setHorizontalSpacing(12)
        grade.setVerticalSpacing(10)

        lbl_inat = QLabel("Token iNaturalist")
        lbl_inat.setObjectName("cfg_card_desc")
        self.input_inat = QLineEdit()
        self.input_inat.setPlaceholderText("Cole seu token JWT do iNaturalist (opcional)")
        self.input_inat.setEchoMode(QLineEdit.EchoMode.Password)
        btn_ver_inat = QPushButton("Mostrar")
        btn_ver_inat.setObjectName("cfg_btn_ghost")
        btn_ver_inat.setCursor(Qt.PointingHandCursor)
        btn_ver_inat.clicked.connect(lambda: self._alternar_visibilidade(self.input_inat, btn_ver_inat))

        lbl_google = QLabel("Chave Google Vision")
        lbl_google.setObjectName("cfg_card_desc")
        self.input_google = QLineEdit()
        self.input_google.setPlaceholderText("Cole sua chave da Google Cloud Vision API (opcional)")
        self.input_google.setEchoMode(QLineEdit.EchoMode.Password)
        btn_ver_google = QPushButton("Mostrar")
        btn_ver_google.setObjectName("cfg_btn_ghost")
        btn_ver_google.setCursor(Qt.PointingHandCursor)
        btn_ver_google.clicked.connect(lambda: self._alternar_visibilidade(self.input_google, btn_ver_google))

        grade.addWidget(lbl_inat, 0, 0)
        grade.addWidget(self.input_inat, 0, 1)
        grade.addWidget(btn_ver_inat, 0, 2)
        grade.addWidget(lbl_google, 1, 0)
        grade.addWidget(self.input_google, 1, 1)
        grade.addWidget(btn_ver_google, 1, 2)
        grade.setColumnStretch(1, 1)
        lay_card.addLayout(grade)

        sep = QFrame()
        sep.setObjectName("cfg_separador")
        sep.setFixedHeight(1)
        lay_card.addWidget(sep)

        linha_teste = QHBoxLayout()
        lbl_priv = QLabel("Suas chaves ficam apenas no config.json local e são mascaradas nos logs.")
        lbl_priv.setObjectName("cfg_card_desc")
        lbl_priv.setWordWrap(True)
        linha_teste.addWidget(lbl_priv, 1)
        self.btn_test = QPushButton("Testar chaves")
        self.btn_test.setObjectName("cfg_btn_secundario")
        self.btn_test.setCursor(Qt.PointingHandCursor)
        self.btn_test.clicked.connect(self.test_keys)
        linha_teste.addWidget(self.btn_test)
        lay_card.addLayout(linha_teste)

        self.banner_chaves = QFrame()
        self.banner_chaves.setObjectName("cfg_banner_chaves")
        lay_ban = QHBoxLayout(self.banner_chaves)
        lay_ban.setContentsMargins(12, 10, 12, 10)
        self.lbl_status_chaves = QLabel()
        self.lbl_status_chaves.setObjectName("cfg_banner_texto")
        self.lbl_status_chaves.setWordWrap(True)
        lay_ban.addWidget(self.lbl_status_chaves, 1)
        self.banner_chaves.setVisible(False)
        lay_card.addWidget(self.banner_chaves)

        lay.addWidget(card)
        lay.addStretch(1)
        return _envolver_rolagem(cont)

    def _criar_secao_stamps(self) -> QScrollArea:
        cont = QWidget()
        lay = QVBoxLayout(cont)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(14)

        lay.addWidget(_criar_cabecalho_secao(
            "iBirder Stamps",
            "Publique seu álbum online de fotos na sua própria conta gratuita da Cloudflare (sem cartão de crédito).",
        ))

        card, lay_card = _criar_card()
        self.painel_stamps = PainelContaStamps(card, destaque_primario=False)
        lay_card.addWidget(self.painel_stamps)
        lay.addWidget(card)
        lay.addStretch(1)
        return _envolver_rolagem(cont)

    @staticmethod
    def _alternar_visibilidade(campo: QLineEdit, botao: QPushButton):
        visivel = campo.echoMode() == QLineEdit.EchoMode.Normal
        campo.setEchoMode(QLineEdit.EchoMode.Password if visivel else QLineEdit.EchoMode.Normal)
        botao.setText("Mostrar" if visivel else "Ocultar")

    def _ao_trocar_secao(self, indice: int):
        for i, btn in enumerate(self._botoes_nav):
            btn.setProperty("ativo", "true" if i == indice else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        # Mantém visibilidade do botão de teste coerente com a seção de nuvem
        self.btn_test.setVisible(indice == 2)

    def _atualizar_logo(self):
        caminho = Path(StyleManager.caminho_logo("horizontal"))
        if caminho.exists():
            pix = QPixmap(str(caminho))
            if not pix.isNull():
                self.lbl_logo.setPixmap(pix.scaledToHeight(26, Qt.SmoothTransformation))
                return
        self.lbl_logo.setText("iBirder")

    def _atualizar_botao_tema_topo(self):
        self.btn_tema_topo.setText("Claro" if StyleManager.modo_escuro() else "Escuro")

    def _alternar_tema_rapido(self):
        alvo = "claro" if StyleManager.modo_escuro() else "escuro"
        if alvo in self.botoes_modo:
            self.botoes_modo[alvo].setChecked(True)

    def _ao_mudar_tema(self, _id_tema: str):
        self._atualizar_logo()
        self._atualizar_botao_tema_topo()

    def _mostrar_status_chaves(self, estado: str, mensagem: str):
        self.banner_chaves.setProperty("estado", estado)
        self.lbl_status_chaves.setProperty("estado", estado)
        self.lbl_status_chaves.setText(mensagem)
        for w in (self.banner_chaves, self.lbl_status_chaves):
            w.style().unpolish(w)
            w.style().polish(w)
        self.banner_chaves.setVisible(True)

    def test_keys(self):
        from core.diagnostico_apis import normalizar_token_inat

        inat_token = normalizar_token_inat(self.input_inat.text())
        google_key = self.input_google.text().strip()
        self.input_inat.setText(inat_token)

        if not inat_token and not google_key:
            self._mostrar_status_chaves(
                "aviso",
                "Nenhuma chave informada: cole ao menos o token do iNaturalist ou a chave do Google Vision para testar.",
            )
            return

        QApplication.setOverrideCursor(QCursor(Qt.WaitCursor))
        partes: list[str] = []
        alguma_falha = False

        from core import http
        from core.diagnostico_apis import diagnosticar_google_vision, diagnosticar_inaturalist

        try:
            if inat_token:
                try:
                    headers = {"Authorization": f"Bearer {inat_token}"}
                    resp = http.get_session().get("https://api.inaturalist.org/v1/users/me", headers=headers, timeout=10)
                    ok, texto = diagnosticar_inaturalist(resp.status_code)
                except Exception as e:
                    ok, texto = False, f"Sem conexão com o iNaturalist ({e.__class__.__name__})."
                if not ok:
                    alguma_falha = True
                partes.append(f"iNaturalist: {texto}")

            if google_key:
                try:
                    url = f"https://vision.googleapis.com/v1/images:annotate?key={google_key}"
                    resp = requests.post(url, json={"requests": []}, timeout=10)
                    try:
                        corpo = resp.json()
                    except ValueError:
                        corpo = {}
                    ok, texto = diagnosticar_google_vision(resp.status_code, corpo)
                except Exception as e:
                    ok, texto = False, f"Sem conexão com o Google ({e.__class__.__name__})."
                if not ok:
                    alguma_falha = True
                partes.append(f"Google Vision: {texto}")
        finally:
            QApplication.restoreOverrideCursor()

        self._mostrar_status_chaves("erro" if alguma_falha else "ok", " | ".join(partes))

    def _show_help(self):
        from ui.dialogs.manual_dialog import ManualUsuarioDialog

        dialog = ManualUsuarioDialog(self, secao_inicial="nuvem")
        dialog.exec()

    def load_data(self):
        self.input_inat.setText(self.config.get("inat_api_token", ""))
        self.input_google.setText(self.config.get("google_vision_api_key", ""))
        self.chk_atualizacoes.setChecked(bool(self.config.get("verificar_atualizacoes", True)))
        self.chk_sem_gps_brasil.setChecked(bool(self.config.get("ia_sem_gps_brasil", True)))
        self.chk_animacoes.setChecked(bool(self.config.get("animacoes", True)))
        self.chk_memoria.setChecked(bool(self.config.get("ia_memoria", True)))
        self.painel_stamps.carregar_de_config(self.config)
        self._atualizar_memoria()

        btn_modo = self.botoes_modo[self._modo_salvo]
        btn_modo.blockSignals(True)
        btn_modo.setChecked(True)
        btn_modo.blockSignals(False)

        id_lay = LAYOUTS_RENOMEADOS.get(self._layout_salvo, self._layout_salvo)
        btn_lay = self.botoes_layout.get(id_lay) or self.botoes_layout[LAYOUT_PADRAO]
        btn_lay.blockSignals(True)
        btn_lay.setChecked(True)
        btn_lay.blockSignals(False)
        cartao = btn_lay.parentWidget()
        if isinstance(cartao, CartaoLayout):
            cartao._marcar(True)

    def _atualizar_memoria(self):
        try:
            from core.memoria_ia import memoria_padrao
            contagem = memoria_padrao().contagem()
        except Exception as e:
            logging.error(f"Memória da IA ilegível: {e}")
            contagem = {}
        fotos = sum(contagem.values())
        if fotos:
            self.lbl_memoria.setText(f"A memória tem {fotos} foto(s) de {len(contagem)} espécie(s).")
        else:
            self.lbl_memoria.setText("A memória está vazia: ela cresce a cada foto gravada com espécie.")
        self.btn_zerar_memoria.setEnabled(bool(fotos))

    def _zerar_memoria(self):
        resposta = QMessageBox.question(
            self,
            "Zerar memória da IA",
            "Apagar tudo o que a IA aprendeu com as fotos gravadas? As fotos e os dados gravados nelas "
            "não mudam, mas a memória não pode ser recuperada.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            return
        from core.memoria_ia import memoria_padrao
        memoria_padrao().zerar()
        self._atualizar_memoria()

    def _layout_escolhido(self) -> str:
        for id_layout, botao in self.botoes_layout.items():
            if botao.isChecked():
                return id_layout
        return self._layout_salvo

    def _previa_layout(self, id_layout: str):
        janela = self.parent()
        if janela is not None and hasattr(janela, "_aplicar_layout"):
            janela._aplicar_layout(id_layout)

    def _modo_escolhido(self) -> str:
        for modo, botao in self.botoes_modo.items():
            if botao.isChecked():
                return modo
        return self._modo_salvo

    def _previa_tema(self):
        StyleManager.apply_theme(QApplication.instance(), tema=self._tema_salvo, modo=self._modo_escolhido())

    def reject(self):
        self.painel_stamps.aguardar_workers()
        if (StyleManager.tema_atual().id, StyleManager.modo_preferido()) != (self._tema_salvo, self._modo_salvo):
            StyleManager.apply_theme(QApplication.instance(), tema=self._tema_salvo, modo=self._modo_salvo)
        if self._layout_escolhido() != self._layout_salvo:
            self._previa_layout(self._layout_salvo)
        super().reject()

    def closeEvent(self, event):  # noqa: N802 (API Qt)
        self.painel_stamps.aguardar_workers()
        super().closeEvent(event)

    def save_settings(self):
        from core.diagnostico_apis import normalizar_token_inat

        try:
            self.painel_stamps.aplicar_alteracoes_capa_locais()
        except (ValueError, OSError) as e:
            QMessageBox.warning(self, "Foto de capa inválida", str(e))
            return
        self.config["inat_api_token"] = normalizar_token_inat(self.input_inat.text())
        self.config["google_vision_api_key"] = self.input_google.text().strip()
        atual = carregar_config()
        atual.update({
            "inat_api_token": self.config["inat_api_token"],
            "google_vision_api_key": self.config["google_vision_api_key"],
            "verificar_atualizacoes": self.chk_atualizacoes.isChecked(),
            "ia_sem_gps_brasil": self.chk_sem_gps_brasil.isChecked(),
            "ia_memoria": self.chk_memoria.isChecked(),
            "tema": self._tema_salvo,
            "modo": self._modo_escolhido(),
            "layout": self._layout_escolhido(),
            "animacoes": self.chk_animacoes.isChecked(),
        })
        atual.update(self.painel_stamps.coletar_config())
        self.config = atual
        salvar_config(self.config)
        self._modo_salvo = self.config["modo"]
        self._layout_salvo = self.config["layout"]
        definir_animacoes(self.config["animacoes"])
        QMessageBox.information(self, "Sucesso", "Configurações salvas com sucesso.")
        self.accept()

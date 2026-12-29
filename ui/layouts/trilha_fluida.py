#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Layout M2 — Trilha Fluida (v2.0).

Referência aprovada: docs/mockups/mockup_id_m2_trilha.html.
Assistente moderno em 4 passos no topo (Foto · Conferir · Conhecer · Gravar),
sem a coluna lateral pesada da v1.6. O botão iNaturalist fica suprimido
temporariamente (oculto) preservando o contrato de `Paineis`.
"""

from PySide6.QtCore import QObject, Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.style_manager import StyleManager
from ui import estado_identificacao as ei
from ui.layouts.base import Layout, Paineis, coluna_rolavel, encadear_tab
from ui.widgets.componentes_layout import RodapeAcoes

PASSO_FOTO, PASSO_CONFERIR, PASSO_CONHECER, PASSO_GRAVAR = range(4)
PASSOS_NOMES = ("1. Foto", "2. Conferir", "3. Conhecer", "4. Gravar")


class _ControleTrilhaFluida(QObject):
    """Controla o stepper horizontal de 4 passos e acompanha EstadoIdentificacao."""

    def __init__(self, pilha, botoes, btn_voltar, btn_avancar, lbl_status, estado, parent=None):
        super().__init__(parent)
        self._pilha = pilha
        self._botoes = botoes
        self._btn_voltar = btn_voltar
        self._btn_avancar = btn_avancar
        self._lbl_status = lbl_status
        self._estado = estado
        self._atual = PASSO_CONFERIR if (estado and estado.etapa in (ei.CONFERIR, ei.GRAVADA, ei.INCONCLUSIVA)) else PASSO_FOTO

        for idx, btn in enumerate(self._botoes):
            btn.clicked.connect(lambda _checked=False, i=idx: self.ir_para(i))
        self._btn_voltar.clicked.connect(self.voltar)
        self._btn_avancar.clicked.connect(self.avancar)

        if self._estado is not None:
            self._estado.etapa_alterada.connect(self._ao_mudar_etapa)
        self.ir_para(self._atual)

    def _ao_mudar_etapa(self, etapa):
        if etapa == ei.CONFERIR and self._atual == PASSO_FOTO:
            self.ir_para(PASSO_CONFERIR)
        elif etapa == ei.GRAVADA:
            self.ir_para(PASSO_GRAVAR)
        self._atualizar_status()

    def ir_para(self, indice):
        self._atual = max(0, min(len(PASSOS_NOMES) - 1, int(indice)))
        self._pilha.setCurrentIndex(self._atual)
        for idx, btn in enumerate(self._botoes):
            btn.setChecked(idx == self._atual)
        self._btn_voltar.setEnabled(self._atual > 0)
        self._btn_avancar.setEnabled(self._atual < len(PASSOS_NOMES) - 1)
        self._btn_avancar.setText(
            "Confirmar e seguir ›" if self._atual == PASSO_CONFERIR
            else ("Ir para gravar ›" if self._atual == PASSO_CONHECER else "Avançar ›")
        )
        self._atualizar_status()

    def voltar(self):
        if self._atual > 0:
            self.ir_para(self._atual - 1)

    def avancar(self):
        if self._atual < len(PASSOS_NOMES) - 1:
            self.ir_para(self._atual + 1)

    def _atualizar_status(self):
        if self._estado is not None and self._estado.nome_cientifico:
            self._lbl_status.setText(f"Etapa {self._atual + 1} de 4 · {self._estado.nome_cientifico}")
        else:
            self._lbl_status.setText(f"Etapa {self._atual + 1} de 4 · {PASSOS_NOMES[self._atual]}")


class LayoutTrilhaFluida(Layout):
    """Trilha Fluida (M2): assistente limpo em 4 etapas com stepper horizontal."""

    id = "trilha_fluida"
    nome = "Trilha Fluida"
    descricao = "Assistente moderno em 4 passos no topo: Foto, Conferir, Conhecer e Gravar."
    paineis_extras = ("fila", "cartoes")

    def montar(self, p: Paineis, estado=None) -> QWidget:
        raiz = QWidget()
        raiz.setObjectName("layout_trilha_fluida")
        layout = QVBoxLayout(raiz)
        layout.setContentsMargins(
            StyleManager.SPACING_SM, StyleManager.SPACING_XS,
            StyleManager.SPACING_SM, StyleManager.SPACING_SM,
        )
        layout.setSpacing(StyleManager.SPACING_SM)
        layout.addWidget(p.cabecalho)

        # ---- Stepper horizontal de 4 passos ----
        stepper = QHBoxLayout()
        stepper.setSpacing(8)
        stepper.addStretch()
        botoes = []
        for nome_passo in PASSOS_NOMES:
            btn = QPushButton(nome_passo)
            btn.setCheckable(True)
            btn.setProperty("class", "tab-pill")
            btn.setCursor(Qt.PointingHandCursor)
            stepper.addWidget(btn)
            botoes.append(btn)
        stepper.addStretch()
        layout.addLayout(stepper)

        pilha = QStackedWidget()
        pilha.setObjectName("pilha_trilha_fluida")

        # Passo 1: Foto + Fila
        pag_foto = QWidget()
        l_foto = QHBoxLayout(pag_foto)
        l_foto.setContentsMargins(4, 4, 4, 4)
        l_foto.setSpacing(StyleManager.SPACING_MD)
        l_foto.addWidget(p.foto, 3)
        if hasattr(p.fila, "definir_vista"):
            p.fila.definir_vista("lista")
        p.fila.setMaximumHeight(16777215)
        l_foto.addWidget(p.fila, 2)
        pilha.addWidget(pag_foto)

        # Passo 2: Conferir (Sua foto × Referência + candidatas)
        pag_conferir = QWidget()
        l_conf = QHBoxLayout(pag_conferir)
        l_conf.setContentsMargins(4, 4, 4, 4)
        l_conf.setSpacing(StyleManager.SPACING_MD)
        col_ref = QVBoxLayout()
        col_ref.setSpacing(6)
        col_ref.addWidget(p.referencia, 1)
        barra_img = QHBoxLayout()
        barra_img.addWidget(p.btn_lens)
        barra_img.addWidget(p.btn_fonte)
        barra_img.addStretch()
        col_ref.addLayout(barra_img)
        l_conf.addLayout(col_ref, 3)
        l_conf.addWidget(coluna_rolavel(p.identificacao, p.cartoes, margem=4, espaco=10), 2)
        pilha.addWidget(pag_conferir)

        # Passo 3: Conhecer (2 colunas limpas)
        pag_conhecer = QWidget()
        l_conh = QHBoxLayout(pag_conhecer)
        l_conh.setContentsMargins(4, 4, 4, 4)
        l_conh.setSpacing(StyleManager.SPACING_MD)
        l_conh.addWidget(
            coluna_rolavel(p.descricao, p.etimologia, p.taxonomia, p.conservacao, p.buscas, margem=4, espaco=10),
            1,
        )
        l_conh.addWidget(coluna_rolavel(p.mapa, p.geo, p.sons, margem=4, espaco=10), 1)
        pilha.addWidget(pag_conhecer)

        # Passo 4: Gravar e publicar (2 cards/ações + Nova identificação)
        pag_gravar = QWidget()
        l_grav = QVBoxLayout(pag_gravar)
        l_grav.setContentsMargins(24, 24, 24, 24)
        l_grav.setSpacing(16)
        l_grav.addStretch()
        lbl_pronto = QLabel("Tudo pronto para gravar e publicar")
        lbl_pronto.setAlignment(Qt.AlignCenter)
        lbl_pronto.setObjectName("titulo_secao_grande")
        l_grav.addWidget(lbl_pronto)

        linha_acoes = QHBoxLayout()
        linha_acoes.setSpacing(12)
        linha_acoes.addStretch()
        p.btn_publicar.setVisible(False)
        linha_acoes.addWidget(p.btn_publicar)
        linha_acoes.addWidget(p.btn_gravar)
        linha_acoes.addWidget(p.btn_stamps)
        linha_acoes.addWidget(p.btn_nova)
        linha_acoes.addStretch()
        l_grav.addLayout(linha_acoes)
        l_grav.addStretch()
        pilha.addWidget(pag_gravar)

        layout.addWidget(pilha, 1)

        # ---- Rodapé de navegação ----
        rodape = RodapeAcoes()
        btn_voltar = QPushButton("← Voltar")
        btn_voltar.setCursor(Qt.PointingHandCursor)
        lbl_status = QLabel()
        lbl_status.setObjectName("lbl_status_trilha")
        btn_avancar = QPushButton("Confirmar e seguir ›")
        btn_avancar.setProperty("class", "primario")
        btn_avancar.setCursor(Qt.PointingHandCursor)

        rodape.adicionar_esquerda(btn_voltar)
        rodape.adicionar_esquerda(lbl_status)
        rodape.adicionar_direita(btn_avancar)
        layout.addWidget(rodape)

        raiz.controle_trilha = _ControleTrilhaFluida(
            pilha, botoes, btn_voltar, btn_avancar, lbl_status, estado, parent=raiz
        )
        encadear_tab(p)
        return raiz

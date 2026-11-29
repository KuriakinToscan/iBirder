#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Diálogo "Procurar fotos novas": varre uma pasta e as subpastas e lista onde há fotos ainda
não processadas pelo iBirder (core/varredura_pastas.py), sem travar a janela.

Depois de exec(), `pasta_para_fila` tem a pasta que a pessoa pediu para abrir na fila
(ou None). Quem abre o diálogo decide se há fila no layout atual (`permite_fila`).
"""

from __future__ import annotations

import html
import logging
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QSettings, Qt, QThread, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton,
    QTreeWidget, QTreeWidgetItem,
)

from core import varredura_pastas as vp
from core.style_manager import StyleManager
from ui.base.base_dialog import BaseDialog

COL_PASTA, COL_NOVAS, COL_PROCESSADAS, COL_TOTAL = range(4)
PAPEL_CAMINHO = Qt.UserRole + 1


class _ItemNumerico(QTreeWidgetItem):
    """Ordena as colunas de contagem pelo número, e a pasta pelo texto sem caixa."""

    def __lt__(self, outro: QTreeWidgetItem) -> bool:
        arvore = self.treeWidget()
        coluna = arvore.sortColumn() if arvore else COL_PASTA
        if coluna == COL_PASTA:
            return self.text(COL_PASTA).lower() < outro.text(COL_PASTA).lower()
        return (self.data(coluna, Qt.UserRole) or 0) < (outro.data(coluna, Qt.UserRole) or 0)


class VarreduraThread(QThread):
    """Roda vp.varrer fora da interface; cada pasta com fotos chega por `pasta_encontrada`."""

    pasta_encontrada = Signal(object)   # vp.ResultadoPasta
    progresso = Signal(int, int, str)   # pastas visitadas, fotos lidas, pasta atual
    concluida = Signal(object)          # vp.ResultadoVarredura
    falhou = Signal(str)

    def __init__(self, raiz: Path, parent=None) -> None:
        super().__init__(parent)
        self.raiz = Path(raiz)

    def run(self) -> None:
        try:
            resultado = vp.varrer(
                self.raiz,
                cancelado=self.isInterruptionRequested,
                ao_progresso=lambda pastas, fotos, atual: self.progresso.emit(pastas, fotos, str(atual)),
                ao_encontrar=self.pasta_encontrada.emit,
            )
        except (OSError, ValueError) as e:
            logging.error(f"Varredura de pastas falhou em {self.raiz}: {e}")
            self.falhou.emit(str(e))
            return
        except Exception as e:  # nunca derrubar o app por causa da varredura
            logging.exception(f"Erro inesperado na varredura de {self.raiz}")
            self.falhou.emit(f"Erro inesperado: {e}")
            return
        self.concluida.emit(resultado)


class DialogoVarredura(BaseDialog):
    """Lista as subpastas com fotos novas; abre uma delas na fila ou no Explorador."""

    def __init__(self, parent=None, permite_fila: bool = True, pasta_inicial: Optional[str] = None) -> None:
        super().__init__("Procurar fotos novas", parent)
        self.setMinimumSize(640, 460)
        self.resize(820, 580)
        self.permite_fila = permite_fila
        self.pasta_para_fila: Optional[str] = None
        self.raiz: Optional[Path] = None
        self.resultado: Optional[vp.ResultadoVarredura] = None
        self._thread: Optional[VarreduraThread] = None
        self._encontradas: list[vp.ResultadoPasta] = []
        self.settings = QSettings("iBirder", "App")

        titulo = QLabel("Procurar fotos novas em uma pasta e nas subpastas")
        StyleManager.estilizar(titulo, "font-family: 'var(--fonte_titulo)'; font-size: 16px; font-weight: bold; color: var(--texto);")
        self.main_layout.addWidget(titulo)

        explicacao = QLabel(
            "Escolha uma pasta: o iBirder olha todas as subpastas e mostra quantas fotos JPG e PNG "
            "ainda não têm dados gravados por ele. Nada é alterado nas fotos.")
        explicacao.setWordWrap(True)
        StyleManager.estilizar(explicacao, "color: var(--texto_secundario);")
        self.main_layout.addWidget(explicacao)

        # Pasta escolhida + botões
        linha = QHBoxLayout()
        self.lbl_pasta = QLabel("Nenhuma pasta escolhida")
        self.lbl_pasta.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lbl_pasta.setMinimumWidth(1)
        StyleManager.estilizar(self.lbl_pasta, "color: var(--texto); font-weight: 600;")
        linha.addWidget(self.lbl_pasta, stretch=1)
        self.btn_escolher = QPushButton("Escolher pasta...")
        self.btn_escolher.setCursor(Qt.PointingHandCursor)
        self.btn_escolher.clicked.connect(self.escolher_pasta)
        linha.addWidget(self.btn_escolher)
        self.btn_parar = QPushButton("Parar")
        self.btn_parar.setCursor(Qt.PointingHandCursor)
        self.btn_parar.clicked.connect(self.parar)
        self.btn_parar.setVisible(False)
        linha.addWidget(self.btn_parar)
        self.main_layout.addLayout(linha)

        self.lbl_status = QLabel("")
        self.lbl_status.setWordWrap(True)
        StyleManager.estilizar(self.lbl_status, "color: var(--texto_secundario);")
        self.main_layout.addWidget(self.lbl_status)

        self.chk_todas = QCheckBox("Mostrar também as pastas sem fotos novas")
        self.chk_todas.toggled.connect(self._refazer_lista)
        self.main_layout.addWidget(self.chk_todas)

        self.arvore = QTreeWidget()
        self.arvore.setColumnCount(4)
        self.arvore.setHeaderLabels(["Pasta", "Fotos novas", "Já processadas", "Total"])
        self.arvore.setRootIsDecorated(False)
        self.arvore.setUniformRowHeights(True)
        self.arvore.setAlternatingRowColors(True)
        self.arvore.setSelectionMode(QAbstractItemView.SingleSelection)
        self.arvore.setSortingEnabled(True)
        self.arvore.sortByColumn(COL_PASTA, Qt.AscendingOrder)
        cabecalho = self.arvore.header()
        cabecalho.setStretchLastSection(False)
        cabecalho.setSectionResizeMode(COL_PASTA, QHeaderView.Stretch)
        for coluna in (COL_NOVAS, COL_PROCESSADAS, COL_TOTAL):
            cabecalho.setSectionResizeMode(coluna, QHeaderView.ResizeToContents)
        self.arvore.itemSelectionChanged.connect(self._atualizar_botoes)
        self.arvore.itemDoubleClicked.connect(lambda *_: self._acao_padrao())
        self.main_layout.addWidget(self.arvore, stretch=1)

        self.lbl_inacessiveis = QLabel("")
        self.lbl_inacessiveis.setWordWrap(True)
        self.lbl_inacessiveis.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lbl_inacessiveis.setVisible(False)
        StyleManager.estilizar(self.lbl_inacessiveis, "color: var(--texto_secundario); font-size: 12px;")
        self.main_layout.addWidget(self.lbl_inacessiveis)

        if not permite_fila:
            dica = QLabel("Para trabalhar uma pasta foto por foto, use um layout com fila "
                          "(Trilha, Mesa de luz ou Foco, em Configurações).")
            dica.setWordWrap(True)
            StyleManager.estilizar(dica, "color: var(--texto_secundario); font-size: 12px;")
            self.main_layout.addWidget(dica)

        botoes = QHBoxLayout()
        self.btn_explorador = QPushButton("Mostrar no Explorador")
        self.btn_explorador.setCursor(Qt.PointingHandCursor)
        self.btn_explorador.clicked.connect(self.abrir_no_explorador)
        botoes.addWidget(self.btn_explorador)
        botoes.addStretch()
        self.btn_fechar = QPushButton("Fechar")
        self.btn_fechar.setCursor(Qt.PointingHandCursor)
        self.btn_fechar.clicked.connect(self.reject)
        botoes.addWidget(self.btn_fechar)
        self.btn_fila = QPushButton("Abrir na fila")
        self.btn_fila.setCursor(Qt.PointingHandCursor)
        self.btn_fila.setProperty("class", "primario")
        self.btn_fila.clicked.connect(self.abrir_na_fila)
        self.btn_fila.setVisible(permite_fila)
        botoes.addWidget(self.btn_fila)
        for botao in (self.btn_explorador, self.btn_fechar, self.btn_fila):
            botao.setMinimumHeight(34)
        self.main_layout.addLayout(botoes)

        self._atualizar_botoes()
        if pasta_inicial:
            self.iniciar(pasta_inicial)

    # --- Varredura ---

    def escolher_pasta(self) -> None:
        inicial = str(self.raiz) if self.raiz else self.settings.value("last_folder", "")
        pasta = QFileDialog.getExistingDirectory(self, "Escolher a pasta para procurar", inicial)
        if pasta:
            self.iniciar(pasta)

    def iniciar(self, pasta: str | Path) -> None:
        """Começa (ou recomeça) a varredura de `pasta`."""
        self.parar(esperar=True)
        self.raiz = Path(pasta)
        self.resultado = None
        self._encontradas = []
        self.arvore.clear()
        self.lbl_pasta.setText(str(self.raiz))
        self.lbl_pasta.setToolTip(str(self.raiz))
        self.lbl_inacessiveis.setVisible(False)
        self.lbl_status.setText("Procurando...")
        self._thread = VarreduraThread(self.raiz, self)
        self._thread.pasta_encontrada.connect(self._ao_encontrar)
        self._thread.progresso.connect(self._ao_progresso)
        self._thread.concluida.connect(self._ao_concluir)
        self._thread.falhou.connect(self._ao_falhar)
        self._thread.start()
        self._atualizar_botoes()

    def em_andamento(self) -> bool:
        return self._thread is not None and self._thread.isRunning()

    def parar(self, esperar: bool = False) -> None:
        """Pede para a varredura parar (o resultado parcial chega por `concluida`)."""
        if self._thread is None:
            return
        if self._thread.isRunning():
            self._thread.requestInterruption()
            if esperar:
                self._thread.wait(5000)
        if esperar:
            for sinal in (self._thread.pasta_encontrada, self._thread.progresso,
                          self._thread.concluida, self._thread.falhou):
                try:
                    sinal.disconnect()
                except (RuntimeError, TypeError):
                    pass
            self._thread = None
        self._atualizar_botoes()

    def _ao_progresso(self, pastas: int, fotos: int, atual: str) -> None:
        relativo = vp.caminho_relativo(Path(atual), self.raiz) if self.raiz else atual
        self.lbl_status.setText(
            f"Procurando... {vp.formatar_numero(pastas)} pastas olhadas, "
            f"{vp.formatar_numero(fotos)} fotos conferidas. Agora: {relativo}")

    def _ao_encontrar(self, item: vp.ResultadoPasta) -> None:
        self._encontradas.append(item)
        if item.novas or self.chk_todas.isChecked():
            self._adicionar_linha(item)

    def _ao_concluir(self, resultado: vp.ResultadoVarredura) -> None:
        self.resultado = resultado
        self._thread = None
        self.lbl_status.setText(vp.resumo(resultado))
        if resultado.inacessiveis:
            nomes = "<br>".join(html.escape(f"{vp.caminho_relativo(p, resultado.raiz)} ({motivo})")
                                for p, motivo in resultado.inacessiveis[:20])
            resto = len(resultado.inacessiveis) - 20
            if resto > 0:
                nomes += f"<br>... e mais {vp.formatar_numero(resto)}"
            self.lbl_inacessiveis.setText(f"<b>Pastas que não puderam ser lidas:</b><br>{nomes}")
            self.lbl_inacessiveis.setVisible(True)
        self._atualizar_botoes()

    def _ao_falhar(self, mensagem: str) -> None:
        self._thread = None
        self.lbl_status.setText(f"Não foi possível procurar nesta pasta: {mensagem}")
        self._atualizar_botoes()

    # --- Lista ---

    def _adicionar_linha(self, item: vp.ResultadoPasta) -> None:
        linha = _ItemNumerico()
        linha.setText(COL_PASTA, item.relativo if item.relativo != "." else f"{item.caminho.name} (a pasta escolhida)")
        linha.setToolTip(COL_PASTA, str(item.caminho))
        linha.setData(COL_PASTA, PAPEL_CAMINHO, str(item.caminho))
        for coluna, valor in ((COL_NOVAS, item.novas), (COL_PROCESSADAS, item.processadas), (COL_TOTAL, item.total)):
            linha.setText(coluna, vp.formatar_numero(valor))
            linha.setData(coluna, Qt.UserRole, valor)
            linha.setTextAlignment(coluna, Qt.AlignRight | Qt.AlignVCenter)
        if item.novas:
            fonte = linha.font(COL_NOVAS)
            fonte.setBold(True)
            linha.setFont(COL_NOVAS, fonte)
        self.arvore.addTopLevelItem(linha)

    def _refazer_lista(self) -> None:
        self.arvore.setSortingEnabled(False)
        self.arvore.clear()
        for item in self._encontradas:
            if item.novas or self.chk_todas.isChecked():
                self._adicionar_linha(item)
        self.arvore.setSortingEnabled(True)
        self._atualizar_botoes()

    def pasta_selecionada(self) -> Optional[str]:
        itens = self.arvore.selectedItems()
        return itens[0].data(COL_PASTA, PAPEL_CAMINHO) if itens else None

    def linhas_visiveis(self) -> list[tuple[str, int, int, int]]:
        """(pasta, novas, processadas, total) de cada linha, na ordem mostrada (para os testes)."""
        linhas = []
        for i in range(self.arvore.topLevelItemCount()):
            it = self.arvore.topLevelItem(i)
            linhas.append((it.text(COL_PASTA), it.data(COL_NOVAS, Qt.UserRole),
                           it.data(COL_PROCESSADAS, Qt.UserRole), it.data(COL_TOTAL, Qt.UserRole)))
        return linhas

    def _atualizar_botoes(self) -> None:
        andando = self.em_andamento()
        selecionada = self.pasta_selecionada() is not None
        self.btn_parar.setVisible(andando)
        self.btn_explorador.setEnabled(selecionada or self.raiz is not None)
        self.btn_fila.setEnabled(selecionada)

    def _acao_padrao(self) -> None:
        if self.permite_fila:
            self.abrir_na_fila()
        else:
            self.abrir_no_explorador()

    def abrir_na_fila(self) -> None:
        pasta = self.pasta_selecionada()
        if not pasta or not self.permite_fila:
            return
        self.pasta_para_fila = pasta
        self.accept()

    def abrir_no_explorador(self) -> None:
        pasta = self.pasta_selecionada() or (str(self.raiz) if self.raiz else None)
        if pasta:
            QDesktopServices.openUrl(QUrl.fromLocalFile(pasta))

    # --- Fechar ---

    def done(self, resultado: int) -> None:
        """Fechar (botão, Esc, X ou Abrir na fila) sempre para a varredura antes."""
        self.parar(esperar=True)
        super().done(resultado)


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

"""
Interface do Índice de Fotos Processadas do iBirder e da ferramenta de varredura de pastas.

- Exibe todas as imagens já processadas registradas no banco SQLite local.
- Fornece link direto para abrir a imagem, mostrar no Explorador ou abrir no iBirder.
- Mostra status de publicação no iBirder Stamps e no iNaturalist.
- Exibe todos os dados EXIF e XMP da imagem selecionada (armazenados no índice).
- Permite gerenciar pastas do usuário e varrê-las em segundo plano (QThread) para atualizar o índice.
"""

from datetime import datetime
import html
import logging
from pathlib import Path
import sys
import threading

from PySide6.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    Qt,
    QThread,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import QAction, QDesktopServices, QFont, QImageReader, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QTableView,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.indice_fotos import obter_indice
from core.leitor_exif import ler_metadados_completos
from core.style_manager import StyleManager
from core.varredura_indice import varrer_pastas
from ui.base.base_dialog import BaseDialog
from ui.dialogo_aviso import DialogoAviso

QSS_INDICE = """
    QTableView#tabela_indice {
        background-color: var(--superficie);
        alternate-background-color: var(--superficie_alt);
        color: var(--texto);
        border: 1px solid var(--borda);
        border-radius: 6px;
        gridline-color: var(--borda_suave);
        selection-background-color: var(--selecao);
        selection-color: var(--texto);
        font-size: 13px;
    }
    QTableView#tabela_indice::item {
        padding: 4px 8px;
    }
    QHeaderView::section {
        background-color: var(--superficie_alt);
        color: var(--texto_secundario);
        border: none;
        border-bottom: 1px solid var(--borda);
        border-right: 1px solid var(--borda_suave);
        padding: 6px 8px;
        font-weight: bold;
        font-size: 12px;
    }
    QTreeWidget#arvore_exif {
        background-color: var(--superficie);
        alternate-background-color: var(--superficie_alt);
        color: var(--texto);
        border: 1px solid var(--borda);
        border-radius: 6px;
        font-size: 12px;
    }
    QTreeWidget#arvore_exif::item {
        padding: 3px 4px;
    }
    QFrame#cartao_resumo_indice, QFrame#painel_detalhe_indice {
        background-color: var(--superficie);
        border: 1px solid var(--borda);
        border-radius: 8px;
    }
    QFrame#cartao_pub_indice {
        background-color: var(--superficie_alt);
        border: 1px solid var(--borda_suave);
        border-radius: 6px;
    }
    QLabel#previa_indice {
        background-color: var(--superficie_alt);
        border: 1px solid var(--borda_suave);
        border-radius: 6px;
        color: var(--texto_suave);
        font-size: 12px;
    }
    QProgressBar#progresso_varredura {
        border: 1px solid var(--borda);
        border-radius: 4px;
        background-color: var(--superficie_alt);
        text-align: center;
        color: var(--texto);
        font-size: 12px;
        min-height: 18px;
        max-height: 18px;
    }
    QProgressBar#progresso_varredura::chunk {
        background-color: var(--destaque);
        border-radius: 3px;
    }
"""


def _formatar_data_curta(valor):
    texto = str(valor or "").strip()
    if not texto:
        return "—"
    for fmt_in, fmt_out in (
        ("%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"),
        ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M"),
        ("%Y-%m-%d", "%d/%m/%Y"),
    ):
        try:
            return datetime.strptime(texto[:19], fmt_in).strftime(fmt_out)
        except ValueError:
            continue
    return texto


def _formatar_local(reg):
    partes = [p for p in (reg.get("municipio"), reg.get("estado")) if p]
    if partes:
        return ", ".join(partes)
    return reg.get("bioma") or reg.get("pais") or "—"


def _mostrar_no_explorador(caminho):
    arq = Path(caminho)
    if not arq.exists():
        if arq.parent.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(arq.parent)))
        return
    if sys.platform == "win32":
        try:
            from core.processos import iniciar
            iniciar(["explorer", "/select,", str(arq)])
            return
        except OSError:
            pass
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(arq.parent)))


class VarreduraIndiceWorker(QThread):
    """Executa a varredura de pastas em segundo plano sem travar a interface."""

    progresso = Signal(object, str)
    concluido = Signal(object)
    falhou = Signal(str)

    def __init__(self, indice, pastas, incluir_subpastas=True, forcar_releitura=False, parent=None):
        super().__init__(parent)
        self._indice = indice
        self._pastas = list(pastas)
        self._incluir_subpastas = incluir_subpastas
        self._forcar_releitura = forcar_releitura
        self._cancelar = threading.Event()

    def parar(self):
        self._cancelar.set()

    def run(self):
        try:
            resultado = varrer_pastas(
                self._indice,
                self._pastas,
                incluir_subpastas=self._incluir_subpastas,
                forcar_releitura=self._forcar_releitura,
                ao_progresso=lambda res, atual: self.progresso.emit(res, atual),
                cancelar=self._cancelar,
            )
            self.concluido.emit(resultado)
        except Exception as e:
            logging.error(f"Falha na varredura do índice: {e}", exc_info=True)
            self.falhou.emit(str(e))


class ModeloTabelaIndice(QAbstractTableModel):
    """Modelo leve para exibir centenas ou milhares de fotos no QTableView."""

    COLUNAS = (
        ("nome_arquivo", "Arquivo"),
        ("nome_comum", "Nome comum"),
        ("nome_cientifico", "Nome científico"),
        ("local", "Local"),
        ("data_captura", "Data da foto"),
        ("processado_em", "Processado em"),
        ("publicado_stamps", "iBirder Stamps"),
        ("publicado_inat", "iNaturalist"),
    )

    ordenacao_solicitada = Signal(str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._registros = []

    def atualizar(self, registros):
        self.beginResetModel()
        self._registros = list(registros)
        self.endResetModel()

    def registro_em(self, linha):
        if 0 <= linha < len(self._registros):
            return self._registros[linha]
        return None

    def rowCount(self, parent=QModelIndex()):  # noqa: N802
        return 0 if parent.isValid() else len(self._registros)

    def columnCount(self, parent=QModelIndex()):  # noqa: N802
        return 0 if parent.isValid() else len(self.COLUNAS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):  # noqa: N802
        if orientation == Qt.Horizontal and role == Qt.DisplayRole and 0 <= section < len(self.COLUNAS):
            return self.COLUNAS[section][1]
        return None

    def sort(self, column, order=Qt.AscendingOrder):
        if 0 <= column < len(self.COLUNAS):
            chave = self.COLUNAS[column][0]
            self.ordenacao_solicitada.emit(chave, order == Qt.DescendingOrder)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        reg = self._registros[index.row()]
        col = index.column()

        if role == Qt.DisplayRole:
            if col == 0:
                prefixo = "[Ausente] " if reg.get("arquivo_ausente") else ""
                return prefixo + (reg.get("nome_arquivo") or "")
            if col == 1:
                return reg.get("nome_comum") or "—"
            if col == 2:
                return reg.get("nome_cientifico") or "—"
            if col == 3:
                return _formatar_local(reg)
            if col == 4:
                return _formatar_data_curta(reg.get("data_captura"))
            if col == 5:
                return _formatar_data_curta(reg.get("processado_em"))
            if col == 6:
                if reg.get("publicado_stamps"):
                    sid = reg.get("stamps_id")
                    return f"✓ Publicado ({sid})" if sid else "✓ Publicado"
                return "Pendente"
            if col == 7:
                if reg.get("publicado_inat"):
                    return f"✓ {reg.get('inat_id')}" if reg.get("inat_id") else "✓ Publicado"
                return "—"

        if role == Qt.ToolTipRole:
            if col == 0:
                aviso = " (arquivo não encontrado neste caminho)" if reg.get("arquivo_ausente") else ""
                return f"{reg.get('caminho', '')}{aviso}"
            if col == 6 and reg.get("stamps_detalhe"):
                return reg["stamps_detalhe"]
            if col == 7 and reg.get("inat_id"):
                return f"https://www.inaturalist.org/observations/{reg['inat_id']}"

        if role == Qt.FontRole:
            if col == 0 and not reg.get("arquivo_ausente"):
                fonte = QFont()
                fonte.setUnderline(True)
                return fonte
            if col == 2:
                fonte = QFont()
                fonte.setItalic(True)
                return fonte
            if col == 6 and reg.get("publicado_stamps"):
                fonte = QFont()
                fonte.setBold(True)
                return fonte

        if role == Qt.ForegroundRole:
            if col == 0:
                return StyleManager.qcor("texto_suave" if reg.get("arquivo_ausente") else "link")
            if col == 6:
                return StyleManager.qcor("sucesso_texto" if reg.get("publicado_stamps") else "texto_suave")
            if col == 7:
                return StyleManager.qcor("link" if reg.get("publicado_inat") else "texto_suave")

        if role == Qt.BackgroundRole:
            if col == 6 and reg.get("publicado_stamps"):
                return StyleManager.qcor("sucesso_fundo")

        if role == Qt.TextAlignmentRole:
            if col in (4, 5, 6, 7):
                return int(Qt.AlignVCenter | Qt.AlignCenter)
            return int(Qt.AlignVCenter | Qt.AlignLeft)

        return None


class VarreduraPastasDialog(BaseDialog):
    """Gerencia as pastas indicadas pelo usuário e executa a varredura para atualizar o índice."""

    indice_atualizado = Signal()

    def __init__(self, indice, parent=None):
        super().__init__("Varrer pastas para o índice", parent)
        self.indice = indice
        self.worker = None
        self.setMinimumSize(620, 440)
        self.resize(680, 480)
        StyleManager.estilizar(self, QSS_INDICE)

        intro = QLabel(
            "Indique as pastas onde você guarda suas fotos de aves. O iBirder lê os metadados "
            "locais das imagens, identifica as que já foram processadas (incluindo publicação no "
            "iBirder Stamps) e atualiza o índice sem enviar nada para a internet."
        )
        intro.setWordWrap(True)
        StyleManager.estilizar(intro, "color: var(--texto_secundario); font-size: 13px;")
        self.main_layout.addWidget(intro)

        self.lista_pastas = QListWidget()
        self.lista_pastas.setSelectionMode(QAbstractItemView.SingleSelection)
        self.main_layout.addWidget(self.lista_pastas, stretch=1)

        linha_pastas = QHBoxLayout()
        self.btn_adicionar = QPushButton("Adicionar pasta...")
        self.btn_adicionar.setCursor(Qt.PointingHandCursor)
        self.btn_adicionar.clicked.connect(self._adicionar_pasta)

        self.btn_remover = QPushButton("Remover selecionada")
        self.btn_remover.setProperty("class", "secundario")
        self.btn_remover.setCursor(Qt.PointingHandCursor)
        self.btn_remover.clicked.connect(self._remover_pasta)

        linha_pastas.addWidget(self.btn_adicionar)
        linha_pastas.addWidget(self.btn_remover)
        linha_pastas.addStretch()
        self.main_layout.addLayout(linha_pastas)

        linha_opcoes = QHBoxLayout()
        self.chk_subpastas = QCheckBox("Incluir subpastas")
        self.chk_subpastas.setChecked(True)
        self.chk_forcar = QCheckBox("Forçar releitura completa do EXIF")
        self.chk_forcar.setToolTip("Relê todas as fotos mesmo quando tamanho e data não mudaram.")
        linha_opcoes.addWidget(self.chk_subpastas)
        linha_opcoes.addWidget(self.chk_forcar)
        linha_opcoes.addStretch()
        self.main_layout.addLayout(linha_opcoes)

        self.barra_progresso = QProgressBar()
        self.barra_progresso.setObjectName("progresso_varredura")
        self.barra_progresso.setRange(0, 0)
        self.barra_progresso.setVisible(False)
        self.main_layout.addWidget(self.barra_progresso)

        self.lbl_status = QLabel("Nenhuma varredura iniciada.")
        self.lbl_status.setWordWrap(True)
        StyleManager.estilizar(self.lbl_status, "color: var(--texto_secundario); font-size: 12px;")
        self.main_layout.addWidget(self.lbl_status)

        rodape = QHBoxLayout()
        rodape.addStretch()
        self.btn_parar = QPushButton("Parar")
        self.btn_parar.setProperty("class", "secundario")
        self.btn_parar.setCursor(Qt.PointingHandCursor)
        self.btn_parar.setVisible(False)
        self.btn_parar.clicked.connect(self._parar_varredura)

        self.btn_iniciar = QPushButton("Iniciar varredura")
        self.btn_iniciar.setProperty("class", "primario")
        self.btn_iniciar.setCursor(Qt.PointingHandCursor)
        self.btn_iniciar.clicked.connect(self._iniciar_varredura)

        self.btn_fechar = QPushButton("Fechar")
        self.btn_fechar.setCursor(Qt.PointingHandCursor)
        self.btn_fechar.clicked.connect(self.close)

        for b in (self.btn_parar, self.btn_iniciar, self.btn_fechar):
            rodape.addWidget(b)
        self.main_layout.addLayout(rodape)

        self._carregar_pastas()

    def _carregar_pastas(self):
        self.lista_pastas.clear()
        pastas = self.indice.listar_pastas()
        for p in pastas:
            extra = []
            if p["ultima_varredura"]:
                extra.append(f"última em {_formatar_data_curta(p['ultima_varredura'])}")
                extra.append(f"{p['ultimo_total_processadas']} processadas")
            texto = p["caminho"] + (f"  ({' · '.join(extra)})" if extra else "")
            item = QListWidgetItem(texto)
            item.setData(Qt.UserRole, p["caminho"])
            self.lista_pastas.addItem(item)
        tem = len(pastas) > 0
        self.btn_iniciar.setEnabled(tem)
        self.btn_remover.setEnabled(tem)

    def _adicionar_pasta(self):
        pasta = QFileDialog.getExistingDirectory(self, "Escolher pasta de fotos")
        if not pasta:
            return
        self.indice.adicionar_pasta(pasta, incluir_subpastas=self.chk_subpastas.isChecked())
        self._carregar_pastas()

    def _remover_pasta(self):
        item = self.lista_pastas.currentItem()
        if not item:
            return
        self.indice.remover_pasta(item.data(Qt.UserRole))
        self._carregar_pastas()

    def _definir_varrendo(self, ativo):
        self.barra_progresso.setVisible(ativo)
        self.btn_parar.setVisible(ativo)
        self.btn_iniciar.setEnabled(not ativo and self.lista_pastas.count() > 0)
        self.btn_adicionar.setEnabled(not ativo)
        self.btn_remover.setEnabled(not ativo and self.lista_pastas.count() > 0)
        self.chk_subpastas.setEnabled(not ativo)
        self.chk_forcar.setEnabled(not ativo)

    def _iniciar_varredura(self):
        pastas = self.indice.listar_pastas()
        if not pastas:
            return
        incluir_sub = self.chk_subpastas.isChecked()
        for p in pastas:
            self.indice.adicionar_pasta(p["caminho"], incluir_subpastas=incluir_sub)
        self._definir_varrendo(True)
        self.lbl_status.setText("Varrendo pastas selecionadas...")

        self.worker = VarreduraIndiceWorker(
            self.indice,
            [p["caminho"] for p in pastas],
            incluir_subpastas=incluir_sub,
            forcar_releitura=self.chk_forcar.isChecked(),
            parent=self,
        )
        self.worker.progresso.connect(self._ao_progresso)
        self.worker.concluido.connect(self._ao_concluir)
        self.worker.falhou.connect(self._ao_falhar)
        self.worker.start()

    def _parar_varredura(self):
        if self.worker and self.worker.isRunning():
            self.lbl_status.setText("Interrompendo varredura...")
            self.worker.parar()

    def _ao_progresso(self, res, atual):
        nome = Path(atual).name if atual else ""
        mov = f" · relocalizadas: {res.movidas_atualizadas}" if res.movidas_atualizadas else ""
        self.lbl_status.setText(
            f"Avaliadas: {res.arquivos_avaliados} · Processadas: {res.processadas_encontradas} "
            f"(novas/atualizadas: {res.novas_ou_atualizadas}{mov}) · {nome}"
        )

    def _ao_concluir(self, res):
        self._definir_varrendo(False)
        self._carregar_pastas()
        partes = [
            f"{res.arquivos_avaliados} arquivos avaliados",
            f"{res.processadas_encontradas} processadas pelo iBirder",
            f"{res.novas_ou_atualizadas} novas ou atualizadas",
        ]
        if res.movidas_atualizadas:
            partes.append(f"{res.movidas_atualizadas} relocalizadas (movidas de pasta)")
        if res.sem_alteracao:
            partes.append(f"{res.sem_alteracao} sem alteração")
        if res.marcadas_ausentes:
            partes.append(f"{res.marcadas_ausentes} marcadas como ausentes")
        if res.pastas_inacessiveis:
            partes.append(f"{len(res.pastas_inacessiveis)} pasta(s) inacessível(is)")
        prefixo = "Varredura interrompida: " if res.cancelada else "Varredura concluída: "
        self.lbl_status.setText(prefixo + " · ".join(partes) + ".")
        self.indice_atualizado.emit()

    def _ao_falhar(self, erro):
        self._definir_varrendo(False)
        self.lbl_status.setText(f"Erro na varredura: {erro}")

    def closeEvent(self, evento):  # noqa: N802
        if self.worker and self.worker.isRunning():
            self.worker.parar()
            self.worker.wait(3000)
        super().closeEvent(evento)


class IndiceDialog(BaseDialog):
    """Janela principal do Índice de Fotos Processadas do iBirder."""

    abrir_no_ibirder = Signal(str)

    def __init__(self, indice=None, parent=None):
        super().__init__("Índice de fotos processadas", parent)
        self.indice = indice or obter_indice()
        self._ordem_coluna = "processado_em"
        self._ordem_desc = True
        self._registro_atual = None
        self._worker_rapido = None

        self.setMinimumSize(900, 560)
        self.resize(1180, 720)
        StyleManager.estilizar(self, QSS_INDICE)

        self._timer_busca = QTimer(self)
        self._timer_busca.setSingleShot(True)
        self._timer_busca.setInterval(180)
        self._timer_busca.timeout.connect(self.recarregar)

        self._montar_ui()
        StyleManager.sinal_tema_alterado().connect(self._ao_mudar_tema)
        self.recarregar()

    def _montar_ui(self):
        # 1. Barra superior: resumo e ações
        topo = QFrame()
        topo.setObjectName("cartao_resumo_indice")
        lay_topo = QHBoxLayout(topo)
        lay_topo.setContentsMargins(12, 10, 12, 10)
        lay_topo.setSpacing(10)

        self.lbl_resumo = QLabel()
        self.lbl_resumo.setWordWrap(True)
        lay_topo.addWidget(self.lbl_resumo, stretch=1)

        self.btn_varrer = QPushButton("Varrer pastas...")
        self.btn_varrer.setProperty("class", "primario")
        self.btn_varrer.setCursor(Qt.PointingHandCursor)
        self.btn_varrer.clicked.connect(self._abrir_varredura_pastas)

        self.btn_atualizar_pastas = QPushButton("Atualizar pastas salvas")
        self.btn_atualizar_pastas.setCursor(Qt.PointingHandCursor)
        self.btn_atualizar_pastas.clicked.connect(self._atualizar_pastas_salvas)

        self.btn_exportar = QPushButton("Exportar CSV")
        self.btn_exportar.setProperty("class", "secundario")
        self.btn_exportar.setCursor(Qt.PointingHandCursor)
        self.btn_exportar.clicked.connect(self._exportar_csv)

        for b in (self.btn_varrer, self.btn_atualizar_pastas, self.btn_exportar):
            lay_topo.addWidget(b)
        self.main_layout.addWidget(topo)

        # Barra de progresso para varredura rápida das pastas salvas
        self.caixa_progresso = QWidget()
        lay_prog = QHBoxLayout(self.caixa_progresso)
        lay_prog.setContentsMargins(0, 0, 0, 0)
        lay_prog.setSpacing(8)
        self.barra_progresso = QProgressBar()
        self.barra_progresso.setObjectName("progresso_varredura")
        self.barra_progresso.setRange(0, 0)
        self.lbl_progresso = QLabel("")
        StyleManager.estilizar(self.lbl_progresso, "color: var(--texto_secundario); font-size: 12px;")
        self.btn_parar_rapido = QPushButton("Parar")
        self.btn_parar_rapido.setProperty("class", "secundario")
        self.btn_parar_rapido.setCursor(Qt.PointingHandCursor)
        self.btn_parar_rapido.clicked.connect(self._parar_varredura_rapida)
        lay_prog.addWidget(self.barra_progresso, stretch=1)
        lay_prog.addWidget(self.lbl_progresso, stretch=2)
        lay_prog.addWidget(self.btn_parar_rapido)
        self.caixa_progresso.setVisible(False)
        self.main_layout.addWidget(self.caixa_progresso)

        # 2. Barra de busca e filtros
        filtros = QHBoxLayout()
        filtros.setSpacing(8)

        self.input_busca = QLineEdit()
        self.input_busca.setPlaceholderText("Buscar por espécie, arquivo, local, câmera ou qualquer campo EXIF...")
        self.input_busca.setClearButtonEnabled(True)
        self.input_busca.textChanged.connect(lambda _t: self._timer_busca.start())
        filtros.addWidget(self.input_busca, stretch=2)

        self.combo_stamps = QComboBox()
        self.combo_stamps.addItem("Stamps: todas", "todos")
        self.combo_stamps.addItem("Publicadas no iBirder Stamps", "publicadas")
        self.combo_stamps.addItem("Pendentes no iBirder Stamps", "pendentes")
        self.combo_stamps.currentIndexChanged.connect(self.recarregar)
        filtros.addWidget(self.combo_stamps)

        self.combo_arquivo = QComboBox()
        self.combo_arquivo.addItem("Arquivos: todos", "todos")
        self.combo_arquivo.addItem("Apenas acessíveis", "acessiveis")
        self.combo_arquivo.addItem("Apenas ausentes", "ausentes")
        self.combo_arquivo.currentIndexChanged.connect(self.recarregar)
        filtros.addWidget(self.combo_arquivo)

        self.btn_verificar_arquivos = QPushButton("Verificar arquivos")
        self.btn_verificar_arquivos.setProperty("class", "secundario")
        self.btn_verificar_arquivos.setCursor(Qt.PointingHandCursor)
        self.btn_verificar_arquivos.setToolTip(
            "Confere no disco quais imagens indexadas ainda existem ou foram apagadas/movidas."
        )
        self.btn_verificar_arquivos.clicked.connect(self._verificar_arquivos)
        filtros.addWidget(self.btn_verificar_arquivos)

        self.btn_limpar_ausentes = QPushButton("Limpar ausentes")
        self.btn_limpar_ausentes.setProperty("class", "secundario")
        self.btn_limpar_ausentes.setCursor(Qt.PointingHandCursor)
        self.btn_limpar_ausentes.setVisible(False)
        self.btn_limpar_ausentes.clicked.connect(self._limpar_ausentes)
        filtros.addWidget(self.btn_limpar_ausentes)

        self.main_layout.addLayout(filtros)

        # 3. Área principal mestre-detalhe
        splitter = QSplitter(Qt.Horizontal)

        # Esquerda: Tabela
        self.modelo = ModeloTabelaIndice(self)
        self.modelo.ordenacao_solicitada.connect(self._ao_ordenar)

        self.tabela = QTableView()
        self.tabela.setObjectName("tabela_indice")
        self.tabela.setModel(self.modelo)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabela.setSortingEnabled(True)
        self.tabela.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.verticalHeader().setDefaultSectionSize(30)
        header = self.tabela.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Interactive)
        header.setSectionResizeMode(1, QHeaderView.Interactive)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Interactive)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.tabela.setColumnWidth(0, 210)
        self.tabela.setColumnWidth(1, 150)
        self.tabela.setColumnWidth(3, 150)

        self.tabela.selectionModel().currentRowChanged.connect(self._ao_mudar_selecao)
        self.tabela.clicked.connect(self._ao_clicar_celula)
        self.tabela.doubleClicked.connect(self._ao_duplo_clique)
        self.tabela.customContextMenuRequested.connect(self._abrir_menu_contexto)
        splitter.addWidget(self.tabela)

        # Direita: Painel de detalhes + EXIF completo
        painel = QFrame()
        painel.setObjectName("painel_detalhe_indice")
        lay_det = QVBoxLayout(painel)
        lay_det.setContentsMargins(12, 12, 12, 12)
        lay_det.setSpacing(8)

        cab_det = QHBoxLayout()
        cab_det.setSpacing(10)

        self.lbl_previa = QLabel("Sem foto selecionada")
        self.lbl_previa.setObjectName("previa_indice")
        self.lbl_previa.setAlignment(Qt.AlignCenter)
        self.lbl_previa.setFixedSize(160, 110)
        cab_det.addWidget(self.lbl_previa, 0, Qt.AlignTop)

        col_info = QVBoxLayout()
        col_info.setSpacing(4)
        self.lbl_det_especie = QLabel("Selecione uma foto na lista")
        self.lbl_det_especie.setWordWrap(True)
        StyleManager.estilizar(
            self.lbl_det_especie,
            "font-family: 'var(--fonte_titulo)'; font-size: 15px; font-weight: bold; color: var(--texto);",
        )
        col_info.addWidget(self.lbl_det_especie)

        self.btn_link_imagem = QPushButton("")
        self.btn_link_imagem.setProperty("class", "btn-link")
        self.btn_link_imagem.setCursor(Qt.PointingHandCursor)
        self.btn_link_imagem.setVisible(False)
        self.btn_link_imagem.clicked.connect(self._abrir_imagem_selecionada)
        col_info.addWidget(self.btn_link_imagem)

        self.lbl_det_caminho = QLabel("")
        self.lbl_det_caminho.setWordWrap(True)
        self.lbl_det_caminho.setTextInteractionFlags(Qt.TextSelectableByMouse)
        StyleManager.estilizar(self.lbl_det_caminho, "color: var(--texto_suave); font-size: 12px;")
        col_info.addWidget(self.lbl_det_caminho)
        col_info.addStretch()
        cab_det.addLayout(col_info, stretch=1)
        lay_det.addLayout(cab_det)

        # Botões de ação da foto selecionada
        acoes = QHBoxLayout()
        acoes.setSpacing(6)
        self.btn_abrir_img = QPushButton("Abrir imagem")
        self.btn_mostrar_pasta = QPushButton("Mostrar na pasta")
        self.btn_abrir_app = QPushButton("Abrir no iBirder")
        self.btn_reler = QPushButton("Re-ler EXIF")
        for btn, slot in (
            (self.btn_abrir_img, self._abrir_imagem_selecionada),
            (self.btn_mostrar_pasta, self._mostrar_pasta_selecionada),
            (self.btn_abrir_app, self._abrir_selecionada_no_ibirder),
            (self.btn_reler, self._reler_exif_selecionada),
        ):
            btn.setProperty("class", "secundario")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setEnabled(False)
            btn.clicked.connect(slot)
            acoes.addWidget(btn)
        acoes.addStretch()
        lay_det.addLayout(acoes)

        # Cartão de publicações (iBirder Stamps + iNaturalist)
        card_pub = QFrame()
        card_pub.setObjectName("cartao_pub_indice")
        lay_pub = QVBoxLayout(card_pub)
        lay_pub.setContentsMargins(10, 8, 10, 8)
        lay_pub.setSpacing(4)
        self.lbl_pub_stamps = QLabel("iBirder Stamps: —")
        self.lbl_pub_stamps.setWordWrap(True)
        self.lbl_pub_inat = QLabel("iNaturalist: —")
        self.lbl_pub_inat.setOpenExternalLinks(True)
        self.lbl_pub_inat.setWordWrap(True)
        lay_pub.addWidget(self.lbl_pub_stamps)
        lay_pub.addWidget(self.lbl_pub_inat)
        lay_det.addWidget(card_pub)

        # Cabeçalho + filtro do inspetor EXIF completo
        topo_exif = QHBoxLayout()
        topo_exif.setSpacing(6)
        lbl_exif = QLabel("Todos os dados EXIF e XMP")
        StyleManager.estilizar(lbl_exif, "font-weight: bold; font-size: 13px; color: var(--texto);")
        topo_exif.addWidget(lbl_exif)
        topo_exif.addStretch()

        self.input_filtro_exif = QLineEdit()
        self.input_filtro_exif.setPlaceholderText("Filtrar campo EXIF...")
        self.input_filtro_exif.setClearButtonEnabled(True)
        self.input_filtro_exif.setMaximumWidth(200)
        self.input_filtro_exif.textChanged.connect(self._filtrar_arvore_exif)
        topo_exif.addWidget(self.input_filtro_exif)

        self.btn_copiar_exif = QPushButton("Copiar EXIF")
        self.btn_copiar_exif.setProperty("class", "secundario")
        self.btn_copiar_exif.setCursor(Qt.PointingHandCursor)
        self.btn_copiar_exif.setEnabled(False)
        self.btn_copiar_exif.clicked.connect(self._copiar_exif)
        topo_exif.addWidget(self.btn_copiar_exif)
        lay_det.addLayout(topo_exif)

        self.arvore_exif = QTreeWidget()
        self.arvore_exif.setObjectName("arvore_exif")
        self.arvore_exif.setColumnCount(2)
        self.arvore_exif.setHeaderLabels(["Campo", "Valor"])
        self.arvore_exif.setAlternatingRowColors(True)
        self.arvore_exif.setRootIsDecorated(True)
        self.arvore_exif.setWordWrap(True)
        self.arvore_exif.header().setSectionResizeMode(0, QHeaderView.Interactive)
        self.arvore_exif.header().setSectionResizeMode(1, QHeaderView.Stretch)
        self.arvore_exif.setColumnWidth(0, 175)
        lay_det.addWidget(self.arvore_exif, stretch=1)

        painel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        splitter.addWidget(painel)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([680, 460])
        self.main_layout.addWidget(splitter, stretch=1)

    def _ao_mudar_tema(self, _tema=None):
        self._atualizar_resumo()
        self.modelo.layoutChanged.emit()
        if self._registro_atual:
            self._exibir_detalhe(self._registro_atual)

    def _atualizar_resumo(self):
        stats = self.indice.estatisticas()
        pastas = self.indice.listar_pastas()
        ausentes = stats["ausentes"]
        self.btn_limpar_ausentes.setVisible(ausentes > 0)
        self.btn_limpar_ausentes.setText(f"Limpar ausentes ({ausentes})")
        self.btn_atualizar_pastas.setToolTip(
            f"Revarrer {len(pastas)} pasta(s) salva(s)" if pastas else "Nenhuma pasta salva ainda — clique para escolher"
        )

        trecho_aus = (
            f" · <span style='color: var(--alerta_texto);'><b>{ausentes}</b> ausente(s)</span>"
            if ausentes
            else ""
        )
        StyleManager.definir_texto(
            self.lbl_resumo,
            "<span style='font-size: 13px; color: var(--texto);'>"
            f"<b>{stats['total']}</b> fotos processadas · "
            f"<b>{stats['especies']}</b> espécies · "
            f"<span style='color: var(--sucesso_texto);'><b>{stats['stamps_publicadas']}</b> no iBirder Stamps</span> · "
            f"<span style='color: var(--texto_secundario);'><b>{stats['stamps_pendentes']}</b> pendentes</span>"
            f"{trecho_aus}</span>",
        )

    def recarregar(self):
        id_selecionado = self._registro_atual["id"] if self._registro_atual else None
        registros = self.indice.buscar(
            texto=self.input_busca.text(),
            filtro_stamps=self.combo_stamps.currentData() or "todos",
            filtro_arquivo=self.combo_arquivo.currentData() or "todos",
            ordem=self._ordem_coluna,
            desc=self._ordem_desc,
        )
        self.modelo.atualizar(registros)
        self._atualizar_resumo()

        if registros:
            linha = 0
            if id_selecionado is not None:
                for i, r in enumerate(registros):
                    if r["id"] == id_selecionado:
                        linha = i
                        break
            self.tabela.selectRow(linha)
            self._carregar_detalhe_por_id(registros[linha]["id"])
        else:
            self._limpar_detalhe()

    def _ao_ordenar(self, coluna, desc):
        self._ordem_coluna = coluna
        self._ordem_desc = desc
        self.recarregar()

    def _ao_mudar_selecao(self, atual, _anterior):
        if not atual.isValid():
            return
        reg = self.modelo.registro_em(atual.row())
        if reg:
            self._carregar_detalhe_por_id(reg["id"])

    def _ao_clicar_celula(self, index):
        if not index.isValid():
            return
        reg = self.modelo.registro_em(index.row())
        if not reg:
            return
        if index.column() == 0 and not reg.get("arquivo_ausente"):
            self._abrir_arquivo_os(reg["caminho"])
        elif index.column() == 7 and reg.get("publicado_inat") and reg.get("inat_id"):
            QDesktopServices.openUrl(QUrl(f"https://www.inaturalist.org/observations/{reg['inat_id']}"))

    def _ao_duplo_clique(self, index):
        if not index.isValid():
            return
        reg = self.modelo.registro_em(index.row())
        if reg and not reg.get("arquivo_ausente"):
            self._abrir_arquivo_os(reg["caminho"])

    def _abrir_menu_contexto(self, pos):
        index = self.tabela.indexAt(pos)
        if not index.isValid():
            return
        self.tabela.selectRow(index.row())
        reg = self.modelo.registro_em(index.row())
        if not reg:
            return
        menu = QMenu(self)
        act_abrir = QAction("Abrir imagem", self)
        act_abrir.setEnabled(not reg.get("arquivo_ausente"))
        act_abrir.triggered.connect(lambda: self._abrir_arquivo_os(reg["caminho"]))

        act_pasta = QAction("Mostrar na pasta", self)
        act_pasta.triggered.connect(lambda: _mostrar_no_explorador(reg["caminho"]))

        act_app = QAction("Abrir no iBirder", self)
        act_app.setEnabled(not reg.get("arquivo_ausente"))
        act_app.triggered.connect(lambda: self._emitir_abrir_no_ibirder(reg["caminho"]))

        act_reler = QAction("Re-ler EXIF da foto", self)
        act_reler.triggered.connect(lambda: self._reler_por_caminho(reg["caminho"]))

        act_remover = QAction("Remover do índice", self)
        act_remover.triggered.connect(lambda: self._remover_registro(reg["id"]))

        for a in (act_abrir, act_pasta, act_app):
            menu.addAction(a)
        menu.addSeparator()
        menu.addAction(act_reler)
        menu.addAction(act_remover)
        menu.exec(self.tabela.viewport().mapToGlobal(pos))

    def _carregar_detalhe_por_id(self, foto_id):
        completo = self.indice.obter_por_id(foto_id)
        if not completo:
            self._limpar_detalhe()
            return
        self._registro_atual = completo
        self._exibir_detalhe(completo)

    def _limpar_detalhe(self):
        self._registro_atual = None
        self.lbl_previa.setPixmap(QPixmap())
        self.lbl_previa.setText("Sem foto selecionada")
        self.lbl_det_especie.setText("Nenhuma foto selecionada")
        self.btn_link_imagem.setVisible(False)
        self.lbl_det_caminho.setText("")
        self.lbl_pub_stamps.setText("iBirder Stamps: —")
        self.lbl_pub_inat.setText("iNaturalist: —")
        self.arvore_exif.clear()
        for b in (self.btn_abrir_img, self.btn_mostrar_pasta, self.btn_abrir_app, self.btn_reler, self.btn_copiar_exif):
            b.setEnabled(False)

    def _carregar_previa(self, caminho):
        arq = Path(caminho)
        if not arq.is_file():
            self.lbl_previa.setPixmap(QPixmap())
            self.lbl_previa.setText("Arquivo ausente")
            return
        try:
            leitor = QImageReader(str(arq))
            leitor.setAutoTransform(True)
            img = leitor.read()
            if img.isNull():
                self.lbl_previa.setPixmap(QPixmap())
                self.lbl_previa.setText("Prévia indisponível")
                return
            pix = QPixmap.fromImage(img).scaled(
                self.lbl_previa.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.lbl_previa.setText("")
            self.lbl_previa.setPixmap(pix)
        except Exception:
            self.lbl_previa.setPixmap(QPixmap())
            self.lbl_previa.setText("Prévia indisponível")

    def _exibir_detalhe(self, reg):
        caminho = reg.get("caminho", "")
        existe = Path(caminho).is_file()
        self._carregar_previa(caminho)

        comum = reg.get("nome_comum") or ""
        cient = reg.get("nome_cientifico") or ""
        if comum and cient:
            titulo = f"{comum} ({cient})"
        else:
            titulo = comum or cient or reg.get("nome_arquivo") or "Foto processada"
        self.lbl_det_especie.setText(titulo)

        self.btn_link_imagem.setText(reg.get("nome_arquivo") or Path(caminho).name)
        self.btn_link_imagem.setVisible(True)
        self.btn_link_imagem.setEnabled(existe)
        self.btn_link_imagem.setToolTip(
            "Abrir imagem no visualizador padrão" if existe else "Arquivo não encontrado no caminho salvo"
        )

        aviso = " [arquivo não encontrado neste caminho]" if not existe else ""
        self.lbl_det_caminho.setText(caminho + aviso)

        self.btn_abrir_img.setEnabled(existe)
        self.btn_mostrar_pasta.setEnabled(True)
        self.btn_abrir_app.setEnabled(existe)
        self.btn_reler.setEnabled(True)
        self.btn_copiar_exif.setEnabled(True)

        # Publicações
        if reg.get("publicado_stamps"):
            sid = html.escape(reg.get("stamps_id") or "")
            sufixo = f" — ID {sid}" if sid else ""
            StyleManager.definir_texto(
                self.lbl_pub_stamps,
                "<span style='font-size: 12px; color: var(--sucesso_texto);'>"
                f"<b>iBirder Stamps:</b> ✓ Publicado{sufixo}</span>",
            )
        else:
            StyleManager.definir_texto(
                self.lbl_pub_stamps,
                "<span style='font-size: 12px; color: var(--texto_secundario);'>"
                "<b>iBirder Stamps:</b> Ainda não publicado</span>",
            )

        if reg.get("publicado_inat") and reg.get("inat_id"):
            iid = html.escape(reg["inat_id"])
            url = f"https://www.inaturalist.org/observations/{iid}"
            StyleManager.definir_texto(
                self.lbl_pub_inat,
                "<span style='font-size: 12px; color: var(--texto);'>"
                f"<b>iNaturalist:</b> ✓ <a href='{url}' style='color: var(--link);'>Observação {iid}</a></span>",
            )
        else:
            StyleManager.definir_texto(
                self.lbl_pub_inat,
                "<span style='font-size: 12px; color: var(--texto_secundario);'>"
                "<b>iNaturalist:</b> Não publicado</span>",
            )

        self._popular_arvore_exif(reg.get("exif_grupos") or {})

    def _popular_arvore_exif(self, grupos):
        self.arvore_exif.clear()
        fonte_grupo = QFont()
        fonte_grupo.setBold(True)
        for nome_grupo, campos in grupos.items():
            if not isinstance(campos, dict) or not campos:
                continue
            item_grupo = QTreeWidgetItem([str(nome_grupo), f"({len(campos)})"])
            item_grupo.setFont(0, fonte_grupo)
            for chave, valor in campos.items():
                val_str = str(valor)
                filho = QTreeWidgetItem([str(chave), val_str])
                filho.setToolTip(1, val_str)
                item_grupo.addChild(filho)
            self.arvore_exif.addTopLevelItem(item_grupo)
            item_grupo.setExpanded(True)
        self._filtrar_arvore_exif(self.input_filtro_exif.text())

    def _filtrar_arvore_exif(self, texto):
        termo = (texto or "").strip().lower()
        for i in range(self.arvore_exif.topLevelItemCount()):
            grupo = self.arvore_exif.topLevelItem(i)
            algum_visivel = False
            for j in range(grupo.childCount()):
                filho = grupo.child(j)
                bate = (
                    not termo
                    or termo in filho.text(0).lower()
                    or termo in filho.text(1).lower()
                    or termo in grupo.text(0).lower()
                )
                filho.setHidden(not bate)
                if bate:
                    algum_visivel = True
            grupo.setHidden(not algum_visivel)

    def _abrir_arquivo_os(self, caminho):
        if not Path(caminho).is_file():
            DialogoAviso(
                "Arquivo não encontrado",
                f"A foto não está mais em:\n{caminho}\n\nFaça uma nova varredura caso ela tenha sido movida.",
                self,
                tipo="info",
            ).exec()
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(caminho)))

    def _abrir_imagem_selecionada(self):
        if self._registro_atual:
            self._abrir_arquivo_os(self._registro_atual["caminho"])

    def _mostrar_pasta_selecionada(self):
        if self._registro_atual:
            _mostrar_no_explorador(self._registro_atual["caminho"])

    def _emitir_abrir_no_ibirder(self, caminho):
        if not Path(caminho).is_file():
            self._abrir_arquivo_os(caminho)
            return
        self.abrir_no_ibirder.emit(str(caminho))

    def _abrir_selecionada_no_ibirder(self):
        if self._registro_atual:
            self._emitir_abrir_no_ibirder(self._registro_atual["caminho"])

    def _reler_por_caminho(self, caminho):
        arq = Path(caminho)
        if not arq.is_file():
            reg = self.indice.obter_por_caminho(caminho)
            if reg:
                reg["arquivo_ausente"] = True
                self.indice.upsert_foto(reg)
                self.recarregar()
            return
        meta = ler_metadados_completos(arq, apenas_processadas=False)
        if meta:
            self.indice.upsert_foto(meta)
            self.recarregar()

    def _reler_exif_selecionada(self):
        if self._registro_atual:
            self._reler_por_caminho(self._registro_atual["caminho"])

    def _remover_registro(self, foto_id):
        self.indice.remover_por_ids([foto_id])
        self.recarregar()

    def _copiar_exif(self):
        if not self._registro_atual:
            return
        linhas = []
        for grupo, campos in (self._registro_atual.get("exif_grupos") or {}).items():
            linhas.append(f"[{grupo}]")
            for k, v in campos.items():
                linhas.append(f"{k}: {v}")
            linhas.append("")
        QApplication.clipboard().setText("\n".join(linhas).strip())

    def _verificar_arquivos(self):
        res = self.indice.verificar_arquivos_existentes()
        self.recarregar()
        partes = [f"{res['total_ausentes']} arquivo(s) ausente(s) no total"]
        if res["ausentes_novos"]:
            partes.append(f"{res['ausentes_novos']} marcado(s) como ausente(s) agora")
        if res["reativados"]:
            partes.append(f"{res['reativados']} reencontrado(s)")
        dica = (
            "\n\nSe alguma foto foi movida para outra pasta, use \"Varrer pastas...\" na pasta de destino "
            "para atualizar automaticamente a nova localização."
            if res["total_ausentes"]
            else ""
        )
        DialogoAviso("Verificação de arquivos", " · ".join(partes) + "." + dica, self, tipo="info").exec()

    def _limpar_ausentes(self):
        qtd = self.indice.estatisticas()["ausentes"]
        if qtd <= 0:
            return
        pergunta = DialogoAviso(
            "Limpar arquivos ausentes",
            f"Remover {qtd} registro(s) cujo arquivo não existe mais no caminho salvo?",
            self,
            tipo="pergunta",
        )
        if pergunta.exec():
            self.indice.limpar_ausentes()
            self.recarregar()

    def _abrir_varredura_pastas(self):
        dlg = VarreduraPastasDialog(self.indice, self)
        dlg.indice_atualizado.connect(self.recarregar)
        dlg.exec()

    def _atualizar_pastas_salvas(self):
        pastas = self.indice.listar_pastas()
        if not pastas:
            self._abrir_varredura_pastas()
            return
        if self._worker_rapido and self._worker_rapido.isRunning():
            return
        self.caixa_progresso.setVisible(True)
        self.lbl_progresso.setText("Atualizando índice a partir das pastas salvas...")
        self.btn_atualizar_pastas.setEnabled(False)
        self.btn_varrer.setEnabled(False)

        self._worker_rapido = VarreduraIndiceWorker(self.indice, pastas, parent=self)
        self._worker_rapido.progresso.connect(
            lambda res, _atual: self.lbl_progresso.setText(
                f"Avaliadas: {res.arquivos_avaliados} · Processadas: {res.processadas_encontradas} "
                f"· Atualizadas: {res.novas_ou_atualizadas}"
                + (f" · Relocalizadas: {res.movidas_atualizadas}" if res.movidas_atualizadas else "")
            )
        )
        self._worker_rapido.concluido.connect(self._ao_concluir_varredura_rapida)
        self._worker_rapido.falhou.connect(self._ao_falhar_varredura_rapida)
        self._worker_rapido.start()

    def _parar_varredura_rapida(self):
        if self._worker_rapido and self._worker_rapido.isRunning():
            self._worker_rapido.parar()

    def _ao_concluir_varredura_rapida(self, _res):
        self.caixa_progresso.setVisible(False)
        self.btn_atualizar_pastas.setEnabled(True)
        self.btn_varrer.setEnabled(True)
        self.recarregar()

    def _ao_falhar_varredura_rapida(self, erro):
        self.caixa_progresso.setVisible(False)
        self.btn_atualizar_pastas.setEnabled(True)
        self.btn_varrer.setEnabled(True)
        DialogoAviso("Erro na varredura", f"Não foi possível atualizar as pastas: {erro}", self, tipo="erro").exec()

    def _exportar_csv(self):
        caminho, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar índice para CSV",
            str(Path.home() / "indice_ibirder.csv"),
            "Planilha CSV (*.csv)",
        )
        if not caminho:
            return
        registros = self.indice.buscar(
            texto=self.input_busca.text(),
            filtro_stamps=self.combo_stamps.currentData() or "todos",
            filtro_arquivo=self.combo_arquivo.currentData() or "todos",
            ordem=self._ordem_coluna,
            desc=self._ordem_desc,
        )
        try:
            qtd = self.indice.exportar_csv(caminho, registros=registros)
            DialogoAviso("Índice exportado", f"{qtd} registro(s) exportado(s) para:\n{caminho}", self, tipo="info").exec()
        except OSError as e:
            DialogoAviso("Erro ao exportar", f"Não foi possível gravar o arquivo CSV: {e}", self, tipo="erro").exec()

    def closeEvent(self, evento):  # noqa: N802
        if self._worker_rapido and self._worker_rapido.isRunning():
            self._worker_rapido.parar()
            self._worker_rapido.wait(3000)
        super().closeEvent(evento)

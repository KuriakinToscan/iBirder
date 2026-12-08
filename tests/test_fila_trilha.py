"""
Fila de fotos na Trilha (08/12/2026): a grade de miniaturas volta depois da Mesa de luz,
o Pular fica na barra inferior (Alt+P) e a foto aberta tem moldura no cartão.
"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtGui import QKeySequence  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402


def _pasta(tmp_path, n=3):
    from PIL import Image
    for i in range(n):
        Image.new("RGB", (60, 40), "white").save(tmp_path / f"IMG_{i:02d}.jpg")
    return tmp_path


def _carregar(fila, pasta):
    """Carrega a pasta e espera a verificação em segundo plano terminar."""
    fila.carregar_pasta(pasta)
    if fila._verificador is not None:
        fila._verificador.wait(5000)
    QApplication.processEvents()


_VIVOS = []  # os layouts montados ficam vivos até o fim do teste (o painel é filho deles)


def _montar(layout, paineis, estado):
    central = layout.montar(paineis, estado)
    _VIVOS.append(central)
    central.resize(1366, 700)
    central.show()
    QApplication.processEvents()
    return central


@pytest.fixture
def ambiente():
    QApplication.instance() or QApplication([])
    from test_layouts import _paineis

    from ui import estado_identificacao as ei
    from ui.widgets.painel_fila import PainelFila

    estado = ei.EstadoIdentificacao()
    paineis = _paineis()
    paineis.fila = PainelFila(estado)
    paineis.fila.abrir_foto.connect(estado.foto_aberta)
    yield paineis, estado
    paineis.fila.encerrar()
    for central in _VIVOS:
        central.close()
    _VIVOS.clear()


def test_grade_volta_depois_da_mesa_de_luz_com_fila_vazia(ambiente, tmp_path):
    from ui.layouts.mesa_luz import LayoutMesaLuz
    from ui.layouts.trilha import LayoutTrilha

    paineis, estado = ambiente
    mesa = _montar(LayoutMesaLuz(), paineis, estado)
    assert not paineis.fila.lista.isVisibleTo(paineis.fila)  # tira vazia: só a barra
    trilha = _montar(LayoutTrilha(), paineis, estado)
    _carregar(paineis.fila, _pasta(tmp_path))
    assert paineis.fila.lista.isVisibleTo(paineis.fila)
    assert paineis.fila.lista.count() == 3
    mesa.close()
    trilha.close()


def test_pular_na_barra_inferior_da_trilha(ambiente, tmp_path):
    from ui import estado_identificacao as ei
    from ui.layouts.trilha import LayoutTrilha

    paineis, estado = ambiente
    central = _montar(LayoutTrilha(), paineis, estado)
    controle = central.controle_trilha
    pular = controle.btn_pular

    # Sem pasta: não aparece (quem trabalha com uma foto só não vê o botão)
    assert not pular.isVisible()
    _carregar(paineis.fila, _pasta(tmp_path))
    assert pular.isVisible() and pular.isEnabled()
    assert pular.shortcut() == QKeySequence("Alt+P")
    assert pular.property("class") == "secundario"
    # Um Pular só por tela: o do painel fica escondido na Trilha
    assert not paineis.fila.btn_pular.isVisibleTo(paineis.fila)

    # Pular pela barra marca a foto aberta e abre a próxima pendente
    aberta = paineis.fila.fila.atual
    pular.click()
    QApplication.processEvents()
    assert paineis.fila.fila.itens[aberta].situacao == "pulada"
    assert paineis.fila.fila.atual == aberta + 1

    # Visível nas etapas antes de gravar; depois de gravar some (Continuar = Próxima foto)
    estado.identificacao_concluida({"nome_cientifico": "Turdus rufiventris", "status_msg": "ok"})
    assert pular.isVisible()
    estado.gravada()
    assert estado.etapa == ei.GRAVADA and not pular.isVisible()
    central.close()


def test_pular_desabilitado_na_ultima_pendente(ambiente, tmp_path):
    from ui.layouts.trilha import LayoutTrilha

    paineis, estado = ambiente
    central = _montar(LayoutTrilha(), paineis, estado)
    _carregar(paineis.fila, _pasta(tmp_path, n=1))
    pular = central.controle_trilha.btn_pular
    assert pular.isVisible() and not pular.isEnabled()
    central.close()


def test_pular_do_painel_volta_fora_da_trilha(ambiente, tmp_path):
    from ui.layouts.foco import LayoutFoco
    from ui.layouts.trilha import LayoutTrilha

    paineis, estado = ambiente
    trilha = _montar(LayoutTrilha(), paineis, estado)
    foco = _montar(LayoutFoco(), paineis, estado)
    assert paineis.fila.btn_pular.isVisibleTo(paineis.fila)
    trilha.close()
    foco.close()


def test_cartao_marca_a_foto_aberta(ambiente, tmp_path):
    from ui.widgets.painel_fila import PAPEL_ATUAL

    paineis, _estado = ambiente
    _carregar(paineis.fila, _pasta(tmp_path))
    atual = paineis.fila.fila.atual
    assert atual is not None
    for i in range(paineis.fila.lista.count()):
        assert bool(paineis.fila.lista.item(i).data(PAPEL_ATUAL)) == (i == atual)


# --- Miniaturas leves em pastas grandes ---

def test_miniatura_sem_transparencia_e_no_tamanho_pedido(tmp_path):
    from PIL import Image
    from PySide6.QtGui import QImage

    from ui.widgets.painel_fila import _miniatura

    Image.new("RGB", (600, 400), "white").save(tmp_path / "paisagem.jpg")
    Image.new("RGB", (300, 450), "white").save(tmp_path / "retrato.jpg")
    paisagem = _miniatura(tmp_path / "paisagem.jpg", 120)
    retrato = _miniatura(tmp_path / "retrato.jpg", 120)
    assert (paisagem.width(), paisagem.height()) == (120, 80)
    assert (retrato.width(), retrato.height()) == (80, 120)
    # RGB, sem canal alfa nem moldura transparente: menos da metade da memória de antes
    assert paisagem.format() == QImage.Format_RGB888
    assert paisagem.sizeInBytes() <= 120 * 120 * 4 // 2


def test_lado_da_miniatura_segue_a_escala_da_tela():
    from ui.widgets.painel_fila import LADO_TIRA_MAX, lado_miniatura

    assert lado_miniatura(1.0) == LADO_TIRA_MAX       # maior lado exibido (tira de 136 px)
    assert lado_miniatura(1.5) == round(LADO_TIRA_MAX * 1.5)
    assert lado_miniatura(3.0) == 2 * LADO_TIRA_MAX   # teto de 272 px


def _verificar_sincrono(caminhos, prioridade=()):
    """Roda o VerificadorFila na própria thread e devolve a ordem dos sinais."""
    from ui.widgets.painel_fila import VerificadorFila

    QApplication.instance() or QApplication([])
    eventos = []
    verificador = VerificadorFila(1, caminhos, lado=64)
    verificador.registro_verificado.connect(lambda g, i, *_: eventos.append(("registro", i)))
    verificador.registros_concluidos.connect(lambda g: eventos.append(("fim_registros", None)))
    verificador.miniatura_pronta.connect(lambda g, i, _img: eventos.append(("miniatura", i)))
    if prioridade:
        verificador.priorizar(prioridade)
    verificador.run()
    return eventos


def test_verificador_le_registros_antes_das_miniaturas(tmp_path):
    caminhos = [p for p in sorted(_pasta(tmp_path, n=4).iterdir())]
    eventos = _verificar_sincrono(caminhos)
    tipos = [t for t, _ in eventos]
    assert tipos == ["registro"] * 4 + ["fim_registros"] + ["miniatura"] * 4


def test_verificador_le_primeiro_as_miniaturas_visiveis(tmp_path):
    caminhos = [p for p in sorted(_pasta(tmp_path, n=8).iterdir())]
    eventos = _verificar_sincrono(caminhos, prioridade=[5, 6])
    miniaturas = [i for t, i in eventos if t == "miniatura"]
    assert miniaturas[:2] == [5, 6]
    assert sorted(miniaturas) == list(range(8))  # e depois todas as outras, uma vez cada


def test_painel_informa_os_indices_visiveis(ambiente, tmp_path):
    from ui.layouts.trilha import LayoutTrilha

    paineis, estado = ambiente
    _montar(LayoutTrilha(), paineis, estado)
    _carregar(paineis.fila, _pasta(tmp_path, n=40))
    visiveis = paineis.fila.indices_visiveis()
    assert 0 in visiveis and 39 not in visiveis
    paineis.fila.lista.scrollToBottom()
    QApplication.processEvents()
    assert 39 in paineis.fila.indices_visiveis()


def test_pular_acompanha_as_fotos_ja_registradas(ambiente, tmp_path, monkeypatch):
    """Depois da 1ª passada, a foto com registro deixa de ser pendente: sem outra, o Pular desabilita."""
    from modules.step6_persistence import registro_ibirder
    from ui.layouts.trilha import LayoutTrilha

    monkeypatch.setattr(registro_ibirder, "ler_registro", lambda c: (
        {"dados": {("Taxonomia", "ScientificName"): "Pitangus sulphuratus"}} if c.name == "IMG_01.jpg" else None))
    paineis, estado = ambiente
    central = _montar(LayoutTrilha(), paineis, estado)
    _carregar(paineis.fila, _pasta(tmp_path, n=2))
    assert paineis.fila.fila.atual == 0
    pular = central.controle_trilha.btn_pular
    assert pular.isVisible() and not pular.isEnabled()


def test_indices_visiveis_no_meio_da_fila(ambiente, tmp_path):
    from ui.layouts.trilha import LayoutTrilha

    paineis, estado = ambiente
    _montar(LayoutTrilha(), paineis, estado)
    _carregar(paineis.fila, _pasta(tmp_path, n=60))
    lista = paineis.fila.lista
    lista.scrollToItem(lista.item(30))
    QApplication.processEvents()
    area = lista.viewport().rect()
    reais = [i for i in range(lista.count()) if lista.visualRect(lista.model().index(i, 0)).intersects(area)]
    visiveis = paineis.fila.indices_visiveis()
    assert visiveis[:len(reais)] == reais  # as que estão à vista vêm primeiro, em ordem

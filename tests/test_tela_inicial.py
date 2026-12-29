"""Testes da Tela Inicial A2 e da versão v2.0 (sem rede)."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from core.config import APP_VERSION  # noqa: E402
from ui.telas import TelaInicial  # noqa: E402


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


def test_versao_2_0():
    assert APP_VERSION == "2.0"


def test_tela_inicial_quatro_cards_e_descricao_no_hover(app):
    tela = TelaInicial()
    assert set(tela.cards) == {"identificar", "indexar", "publicar", "ajuda"}
    # Em repouso a área de descrição abaixo do 4º card fica totalmente vazia
    assert tela.lbl_descricao.text() == ""

    # Hover/foco revela o subtítulo; sair limpa novamente
    tela.cards["indexar"].foco_ou_hover.emit(tela.cards["indexar"].descricao)
    assert "Organize e pesquise" in tela.lbl_descricao.text()
    tela.cards["indexar"].saiu.emit()
    assert tela.lbl_descricao.text() == ""

    sinais = []
    tela.abrir_identificacao.connect(lambda: sinais.append("identificar"))
    tela.abrir_indice.connect(lambda: sinais.append("indexar"))
    tela.abrir_publicar.connect(lambda: sinais.append("publicar"))
    tela.abrir_ajuda.connect(lambda: sinais.append("ajuda"))
    for chave in ("identificar", "indexar", "publicar", "ajuda"):
        tela.cards[chave].click()
    assert sinais == ["identificar", "indexar", "publicar", "ajuda"]

    tela.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)

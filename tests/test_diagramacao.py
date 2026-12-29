"""
Diagramação dos 3 layouts da v2.0 (estudio, trilha_fluida, mesa_luz_unificada).
"""
import os
from dataclasses import fields

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, QRect  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QScrollArea  # noqa: E402

from ui import estado_identificacao as ei  # noqa: E402
from ui.layouts import LAYOUTS, Paineis  # noqa: E402

TAMANHOS = ((1920, 1020), (1366, 705), (1280, 720))


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


def _paineis():
    from ui.custom_widgets import ImageCardWidget
    paineis = Paineis(**{f.name: QLabel(f.name) for f in fields(Paineis)})
    paineis.foto = ImageCardWidget()
    paineis.referencia = ImageCardWidget()
    for nome in ("btn_lens", "btn_fonte", "btn_nova", "btn_gravar", "btn_publicar", "btn_stamps"):
        setattr(paineis, nome, QPushButton(nome))
    return paineis


def _retangulo_na_raiz(widget, raiz):
    return QRect(widget.mapTo(raiz, QPoint(0, 0)), widget.size())


def _dentro_de_rolagem(widget):
    pai = widget.parentWidget()
    while pai is not None:
        if isinstance(pai, QScrollArea):
            return True
        pai = pai.parentWidget()
    return False


@pytest.mark.parametrize("id_layout", ("estudio", "trilha_fluida", "mesa_luz_unificada"))
@pytest.mark.parametrize("largura,altura", TAMANHOS)
def test_botoes_principais_dentro_da_janela(app, id_layout, largura, altura):
    p = _paineis()
    raiz = LAYOUTS[id_layout].montar(p, ei.EstadoIdentificacao())
    raiz.resize(largura, altura)
    raiz.show()
    if id_layout == "trilha_fluida":
        raiz.controle_trilha.ir_para(3)
    QApplication.processEvents()
    try:
        assert not _dentro_de_rolagem(p.btn_gravar)
        assert not _dentro_de_rolagem(p.btn_stamps)
        assert not p.btn_publicar.isVisible()
        for btn in (p.btn_gravar, p.btn_stamps):
            r = _retangulo_na_raiz(btn, raiz)
            assert r.right() <= largura + 2 and r.bottom() <= altura + 2
    finally:
        raiz.close()


@pytest.mark.parametrize("largura,altura", TAMANHOS)
def test_estudio_toggle_foto_unica_e_comparar(app, largura, altura):
    p = _paineis()
    raiz = LAYOUTS["estudio"].montar(p, ei.EstadoIdentificacao())
    raiz.resize(largura, altura)
    raiz.show()
    QApplication.processEvents()
    try:
        assert not p.referencia.isVisible()
        raiz.controle_estudio.mostrar_comparacao()
        QApplication.processEvents()
        assert p.referencia.isVisible()
        assert p.foto.isVisible()
    finally:
        raiz.close()


@pytest.mark.parametrize("largura,altura", TAMANHOS)
def test_mesa_luz_unificada_toggle_lado_a_lado_e_foco(app, largura, altura):
    p = _paineis()
    raiz = LAYOUTS["mesa_luz_unificada"].montar(p, ei.EstadoIdentificacao())
    raiz.resize(largura, altura)
    raiz.show()
    QApplication.processEvents()
    try:
        assert p.foto.isVisible() and p.referencia.isVisible()
        raiz.controle_mesaluz.modo_foco()
        QApplication.processEvents()
        assert p.foto.isVisible() and not p.referencia.isVisible()
    finally:
        raiz.close()

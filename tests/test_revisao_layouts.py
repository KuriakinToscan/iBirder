"""
Revisão dos 3 layouts da v2.0 (estudio, trilha_fluida, mesa_luz_unificada).
"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QApplication, QScrollArea  # noqa: E402
from test_diagramacao import _paineis  # noqa: E402

from ui import estado_identificacao as ei  # noqa: E402
from ui.layouts import LAYOUTS  # noqa: E402


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


def _dentro_de_rolagem(widget):
    pai = widget.parentWidget()
    while pai is not None:
        if isinstance(pai, QScrollArea):
            return True
        pai = pai.parentWidget()
    return False


@pytest.mark.parametrize("id_layout", ("estudio", "trilha_fluida", "mesa_luz_unificada"))
def test_gravar_fora_da_rolagem_e_inat_suprimido(app, id_layout):
    p = _paineis()
    raiz = LAYOUTS[id_layout].montar(p, ei.EstadoIdentificacao())
    raiz.resize(1280, 720)
    raiz.show()
    if id_layout == "trilha_fluida":
        raiz.controle_trilha.ir_para(3)
    QApplication.processEvents()
    try:
        assert not _dentro_de_rolagem(p.btn_gravar)
        assert not _dentro_de_rolagem(p.btn_stamps)
        assert not p.btn_publicar.isVisible()
    finally:
        raiz.close()


@pytest.mark.parametrize("id_layout", ("estudio", "trilha_fluida", "mesa_luz_unificada"))
def test_todos_layouts_declaram_fila_e_cartoes(app, id_layout):
    layout = LAYOUTS[id_layout]
    assert "fila" in layout.paineis_extras
    assert "cartoes" in layout.paineis_extras

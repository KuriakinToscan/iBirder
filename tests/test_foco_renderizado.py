"""
Foco visível de verdade (revisão de estilos, item 1; achado da revisão de código de 09/12/2026):
para cada tipo de botão e cada paleta x modo, a imagem do botão com foco difere da imagem sem
foco em pelo menos um contorno de pixels (80% do perímetro, pelos cantos arredondados), com contraste de 3:1 entre o antes e o depois
(WCAG 2.2, 2.4.11). Testar só a existência da regra :focus não basta: a cascata do QSS pode anulá-la.
"""
import pytest

from core import temas
from core.temas import COMBINACOES

IDS = [f"{t.id}-{t.modo}" for t in COMBINACOES]
# (descrição, classe, objectName)
TIPOS = [
    ("comum", None, None), ("principal", "primario", None), ("secundario", "secundario", None),
    ("chip", "chip", None), ("link", "btn-link", None), ("icone", "icon-btn", None),
    ("passo da Trilha", None, "trilha_passo"), ("seção recolhível", None, "secao_cabecalho"),
]


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _sobre(cor, fundo):
    """Compõe a cor (com alfa) sobre o fundo opaco: o grab() de botão transparente vem com alfa 0."""
    from PySide6.QtGui import QColor
    a = cor.alphaF()
    return QColor.fromRgbF(*(a * c + (1 - a) * f for c, f in zip(
        (cor.redF(), cor.greenF(), cor.blueF()), (fundo.redF(), fundo.greenF(), fundo.blueF()))))


def _imagem(botao):
    from PySide6.QtWidgets import QApplication
    QApplication.processEvents()
    return botao.grab().toImage()


@pytest.mark.parametrize("tema", COMBINACOES, ids=IDS)
def test_foco_muda_o_botao_com_contraste(app, tema):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget

    from core.style_manager import QSS_GLOBAL
    janela = QWidget()
    janela.setStyleSheet(temas.renderizar(QSS_GLOBAL, tema))
    lay = QVBoxLayout(janela)
    botoes = []
    for _desc, classe, nome in TIPOS:
        b = QPushButton("Botão de teste")
        if classe:
            b.setProperty("class", classe)
        if nome:
            b.setObjectName(nome)
        b.setFixedSize(160, 40)
        lay.addWidget(b)
        botoes.append(b)
    ancora = QPushButton("âncora")
    lay.addWidget(ancora)
    janela.show()
    from PySide6.QtGui import QColor
    fundo = QColor(tema.tokens["superficie"])
    falhas = []
    try:
        for (desc, _c, _n), b in zip(TIPOS, botoes):
            ancora.setFocus(Qt.TabFocusReason)
            antes = _imagem(b)
            b.setFocus(Qt.TabFocusReason)
            depois = _imagem(b)
            perimetro = int(0.8 * 2 * (b.width() + b.height()))  # cantos arredondados contam menos
            fortes = 0
            for y in range(antes.height()):
                for x in range(antes.width()):
                    pa = _sobre(antes.pixelColor(x, y), fundo)
                    pd = _sobre(depois.pixelColor(x, y), fundo)
                    if pa != pd and temas.contraste(pa.name(), pd.name()) >= 3:
                        fortes += 1
            if fortes < perimetro:
                falhas.append(f"{desc}: {fortes} px mudam com 3:1 (precisa de {perimetro})")
    finally:
        janela.close()
        janela.deleteLater()
    assert not falhas, f"{tema.id} ({tema.modo}):\n" + "\n".join(falhas)

"""
Revisão dos layouts (rebranding, PR 2; plano aprovado em 09/12/2026, rebranding/revisao_layouts/plano.md).
Achados de três especialistas (UI/UX, acessibilidade, usuário leigo) sobre os 6 layouts.
"""
import math
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtWidgets import QApplication, QScrollArea  # noqa: E402
from test_diagramacao import _paineis  # noqa: E402

from ui import estado_identificacao as ei  # noqa: E402
from ui.layouts import LAYOUTS  # noqa: E402

# Layouts em que Gravar fica numa barra de ações (a Trilha tem o próprio rodapé por etapa)
COM_BARRA = ("completo", "ficha", "mesa_luz", "foco", "cartoes")


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


def _montar(id_layout, largura, altura):
    paineis = _paineis()
    estado = ei.EstadoIdentificacao()
    raiz = LAYOUTS[id_layout].montar(paineis, estado)
    raiz.resize(largura, altura)
    raiz.show()
    controle = getattr(raiz, "controle_cartoes", None)
    if controle is not None and hasattr(controle, "ir_para"):
        controle.ir_para(controle.PAGINA_FICHA) if hasattr(controle, "PAGINA_FICHA") else None
    QApplication.processEvents()
    return raiz, paineis


def _centro(widget, raiz):
    return widget.mapTo(raiz, QPoint(widget.width() // 2, widget.height() // 2))


def _dentro_de_rolagem(widget):
    pai = widget.parentWidget()
    while pai is not None:
        if isinstance(pai, QScrollArea):
            return True
        pai = pai.parentWidget()
    return False


@pytest.mark.parametrize("id_layout", COM_BARRA)
def test_gravar_fora_da_rolagem(app, id_layout):
    """Achado 1: o botão Gravar nunca depende de rolar a tela (Completo o escondia nos 3 tamanhos)."""
    raiz, p = _montar(id_layout, 1366, 705)
    try:
        assert not _dentro_de_rolagem(p.btn_gravar)
    finally:
        raiz.close()


@pytest.mark.parametrize("id_layout", ("completo", "ficha", "mesa_luz"))
@pytest.mark.parametrize("largura,altura", ((1366, 705), (1000, 680)))
def test_nova_identificacao_longe_do_gravar(app, id_layout, largura, altura):
    """Achado 9: "Nova identificação" à esquerda e mais longe do Gravar do que o Publicar."""
    raiz, p = _montar(id_layout, largura, altura)
    try:
        gravar, nova, publicar = (_centro(b, raiz) for b in (p.btn_gravar, p.btn_nova, p.btn_publicar))
        assert p.btn_gravar.isVisible() and p.btn_nova.isVisible()
        assert nova.x() < gravar.x()
        assert math.dist((nova.x(), nova.y()), (gravar.x(), gravar.y())) > \
            math.dist((publicar.x(), publicar.y()), (gravar.x(), gravar.y()))
        if abs(nova.y() - publicar.y()) < 8:  # na mesma linha: com folga (não colado)
            direita_nova = p.btn_nova.mapTo(raiz, QPoint(p.btn_nova.width(), 0)).x()
            assert p.btn_publicar.mapTo(raiz, QPoint(0, 0)).x() - direita_nova >= 24
        fundo = p.btn_gravar.mapTo(raiz, QPoint(0, p.btn_gravar.height()))
        assert fundo.y() <= altura  # dentro da janela, sem rolar
    finally:
        raiz.close()


class _JanelaFalsa:
    """O mínimo de JanelaPrincipal que _mostrar_candidatos usa."""

    def __init__(self, layout):
        from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget
        self.layout_atual = layout
        self.lbl_candidatos = QLabel()
        self.barra_candidatas = QWidget()
        self.layout_candidatas = QHBoxLayout(self.barra_candidatas)

    def _limpar_candidatos(self):
        while self.layout_candidatas.count():
            self.layout_candidatas.takeAt(0).widget().deleteLater()

    def _mostrar_candidatos(self, *args, **kwargs):
        from ui.janela_principal import JanelaPrincipal
        JanelaPrincipal._mostrar_candidatos(self, *args, **kwargs)


@pytest.mark.parametrize("id_layout,chips", [("completo", True), ("ficha", True), ("trilha", False),
                                             ("mesa_luz", False), ("foco", False), ("cartoes", False)])
def test_chips_so_onde_nao_ha_cartoes(app, id_layout, chips):
    """Achado 4: com os cartões de candidatas na tela, os chips repetiam a mesma lista."""
    from ui.janela_principal import JanelaPrincipal
    falsa = _JanelaFalsa(LAYOUTS[id_layout])
    candidatos = [{"nome_cientifico": "Piaya cayana", "confianca": 0.9},
                  {"nome_cientifico": "Turdus leucomelas", "confianca": 0.05}]
    JanelaPrincipal._mostrar_candidatos(falsa, "<b>Outras candidatas</b>", candidatos)
    assert (falsa.layout_candidatas.count() > 0) == chips


def test_recomecar_pede_confirmacao_so_com_trabalho_nao_gravado():
    """Achado 5: Recarregar / Nova identificação apagavam a conferência sem perguntar."""
    estado = ei.EstadoIdentificacao()
    assert not estado.tem_trabalho_nao_gravado()
    estado.foto_aberta("ave.jpg")
    estado.identificacao_concluida({"nome_cientifico": "Piaya cayana", "confianca": 0.9,
                                    "top3": [{"nome_cientifico": "Piaya cayana", "confianca": 0.9}]})
    assert estado.etapa == ei.CONFERIR and estado.tem_trabalho_nao_gravado()
    estado.gravada()
    assert not estado.tem_trabalho_nao_gravado()


def test_botoes_so_de_icone_tem_nome_acessivel(app):
    """Achado 6: botão sem texto precisa de nome para o Narrador (dica não basta)."""
    from PySide6.QtWidgets import QPushButton

    from ui.custom_widgets import ImageCardWidget
    from ui.widgets.cabecalho import Cabecalho
    for widget in (Cabecalho(), ImageCardWidget()):
        for botao in widget.findChildren(QPushButton):
            if not botao.text().strip():
                assert botao.accessibleName(), (type(widget).__name__, botao.toolTip())
        widget.deleteLater()


def test_aviso_da_ia_local_nao_contradiz_o_percentual():
    """Achado 14: "acerta cerca de metade" ao lado de "94%" confundia; a certeza já vem do rótulo pela origem."""
    from modules.step1_identity import id_worker
    import inspect
    fonte = inspect.getsource(id_worker)
    assert "acerta cerca de metade" not in fonte


@pytest.mark.parametrize("tema", __import__("core.temas", fromlist=["COMBINACOES"]).COMBINACOES,
                         ids=lambda t: f"{t.id}-{t.modo}")
def test_barra_de_rolagem_visivel(tema):
    """Achado 13: barra de rolagem de 8 px com 1,3:1 sumia; agora 12 px e alça com 3:1 sobre a superfície."""
    import re

    from core import temas
    from core.style_manager import QSS_GLOBAL
    from test_temas import _regra
    qss = temas.renderizar(QSS_GLOBAL, tema)
    largura = re.search(r"width:\s*(\d+)px", _regra(qss, "QScrollBar:vertical")).group(1)
    assert int(largura) >= 12
    cor = re.search(r"background:\s*(#[0-9A-Fa-f]{6})", _regra(qss, "QScrollBar::handle:vertical")).group(1)
    assert temas.contraste(cor, tema["superficie"]) >= 3


@pytest.mark.parametrize("largura", (260, 400, 900))
def test_convite_do_mapa_cabe_no_mapa(largura):
    """Achado 11: o aviso de mapa sem local saía cortado e cobria o zoom (Ficha e Completo a 1000 px)."""
    from ui.widgets import map_widget
    x, y, w = map_widget.geometria_convite(largura)
    assert x >= 48 and x + w <= largura - 48  # livre dos controles de zoom (canto esquerdo)
    assert w >= 120
    assert map_widget.TEXTO_CONVITE.startswith("Onde foi a foto?")


class _JanelaRecomeco:
    def __init__(self, confirma):
        self.confirma, self.carregadas, self.seletor = confirma, [], 0

    def _confirmar_recomeco(self):
        return self.confirma

    def _carregar_imagem(self, caminho):
        self.carregadas.append(caminho)


@pytest.mark.parametrize("confirma", (True, False))
def test_soltar_outra_foto_pergunta_antes(confirma):
    """Revisão de código (09/12): arrastar ou abrir outra foto também descartava a conferência sem perguntar."""
    from ui.janela_principal import JanelaPrincipal
    falsa = _JanelaRecomeco(confirma)
    JanelaPrincipal._ao_soltar_foto(falsa, "b.jpg")
    assert falsa.carregadas == (["b.jpg"] if confirma else [])


@pytest.mark.parametrize("id_layout,alvo", [("completo", "campo"), ("ficha", "campo"), ("trilha", "fila"),
                                            ("mesa_luz", "fila"), ("foco", "fila"), ("cartoes", "raiz")])
def test_foco_inicial_nao_rouba_os_atalhos(id_layout, alvo):
    """Revisão de código (09/12): com o foco no campo, as setas ← → da Mesa de luz moviam o cursor."""
    from ui.janela_principal import alvo_foco_inicial
    assert alvo_foco_inicial(LAYOUTS[id_layout]) == alvo


def test_chips_voltam_ao_trocar_para_layout_sem_cartoes(app):
    """Revisão de código (09/12): os chips sumiam para sempre e o título ficava sozinho."""
    from ui.janela_principal import JanelaPrincipal
    falsa = _JanelaFalsa(LAYOUTS["trilha"])
    candidatos = [{"nome_cientifico": "Piaya cayana", "confianca": 0.9}]
    JanelaPrincipal._mostrar_candidatos(falsa, "<b>Outras candidatas</b>", candidatos)
    assert "Outras candidatas" not in falsa.lbl_candidatos.text()
    falsa.layout_atual = LAYOUTS["completo"]
    JanelaPrincipal._refazer_candidatos(falsa)
    assert falsa.layout_candidatas.count() == 1
    assert "Outras candidatas" in falsa.lbl_candidatos.text()


@pytest.mark.parametrize("largura,lateral", ((1366, True), (1000, False)))
def test_trilha_estreita_compara_fotos_lado_a_lado(app, largura, lateral):
    """Achado 12: a 1000 px a referência ia para baixo da sua foto; sem a trilha lateral, ficam lado a lado."""
    from ui.widgets.componentes_layout import FotosLadoALado
    raiz, p = _montar("trilha", largura, 680)
    try:
        controle = raiz.controle_trilha
        controle.pilha.setCurrentIndex(2)  # Conferir
        QApplication.processEvents()
        assert controle.lateral.isVisible() == lateral
        assert p.btn_nova.isVisible()  # sem a lateral, "Nova identificação" vai para o rodapé
        fotos = raiz.findChild(FotosLadoALado)
        assert fotos.lado_a_lado()
    finally:
        raiz.close()


@pytest.mark.parametrize("id_layout", list(LAYOUTS))
def test_ordem_do_tab_segue_a_tarefa(app, id_layout):
    """Achado 7: sem setTabOrder, o Tab seguia a ordem de criação dos painéis, não a tarefa."""
    from ui.layouts.base import encadear_tab
    raiz, p = _montar(id_layout, 1366, 705)
    try:
        encadear_tab(p)
        ordem, w = [], p.btn_lens
        for _ in range(400):
            ordem.append(w)
            w = w.nextInFocusChain()
            if w is p.btn_lens:
                break
        esperada = [p.btn_lens, p.btn_fonte, p.btn_nova, p.btn_publicar, p.btn_stamps, p.btn_gravar]
        posicoes = [ordem.index(b) for b in esperada]
        assert posicoes == sorted(posicoes), [b.text() for b in esperada]
    finally:
        raiz.close()


def test_lens_no_foco_fica_com_a_sua_foto(app):
    """Achado 10: no Foco, "Pesquisar com Google Lens" (que pesquisa a SUA foto) ficava na aba da referência."""
    from PySide6.QtWidgets import QTabWidget
    raiz, p = _montar("foco", 1366, 705)
    try:
        pai = p.btn_lens.parentWidget()
        while pai is not None:
            assert not isinstance(pai, QTabWidget)
            pai = pai.parentWidget()
    finally:
        raiz.close()

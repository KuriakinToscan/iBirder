"""
Marca nova no app (rebranding, PR 1; plano aprovado em 09/12/2026): logo, ícone e pino vêm de
assets/marca/ (kit em vetor puro), o logo segue o modo (e uma cor no Alto contraste), e o
cabeçalho fica em 56 px com o logo de pelo menos 160 px de largura.
"""
import os
import re
from pathlib import Path

import pytest

from core import temas
from core.temas import COMBINACOES

RAIZ = Path(__file__).resolve().parent.parent
MARCA = RAIZ / "assets" / "marca"
IDS = [f"{t.id}-{t.modo}" for t in COMBINACOES]


@pytest.fixture(scope="module")
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_svgs_da_marca_sao_vetor_puro_e_leves(app):
    from PySide6.QtSvg import QSvgRenderer
    svgs = sorted(MARCA.glob("*.svg"))
    assert len(svgs) >= 10
    for svg in svgs:
        texto = svg.read_text(encoding="utf-8")
        assert "<image" not in texto, svg.name
        assert svg.stat().st_size < 30_000, svg.name
        assert QSvgRenderer(str(svg)).isValid(), svg.name


def test_ico_tem_todos_os_tamanhos():
    from PIL import Image
    with Image.open(MARCA / "ibirder.ico") as ico:
        tamanhos = {w for w, _h in ico.ico.sizes()}
    assert {16, 20, 24, 32, 40, 48, 64, 128, 256} <= tamanhos


@pytest.mark.parametrize("tema", COMBINACOES, ids=IDS)
@pytest.mark.parametrize("variante", ["horizontal", "vertical", "simbolo"])
def test_logo_existe_em_cada_tema(tema, variante):
    from core import marca
    caminho = RAIZ / "assets" / marca.arquivo_logo(tema, variante)
    assert caminho.is_file(), caminho


def test_alto_contraste_usa_uma_cor():
    from core import marca
    for modo, cor in (("claro", "preto"), ("escuro", "branco")):
        tema = temas.obter_tema("contraste", modo)
        assert f"1cor_{cor}" in marca.arquivo_logo(tema, "horizontal")


@pytest.mark.parametrize("tema", COMBINACOES, ids=IDS)
def test_nome_do_logo_tem_contraste_no_fundo(tema):
    """O nome "iBirder" (o preenchimento que não é o da ave) passa de 4,5:1 sobre o fundo e a superfície."""
    from core import marca
    texto = (RAIZ / "assets" / marca.arquivo_logo(tema, "horizontal")).read_text(encoding="utf-8")
    cores = set(re.findall(r'fill="(#[0-9A-Fa-f]{6})"', texto))
    for fundo in (tema["fundo"], tema["superficie"]):
        assert max(temas.contraste(c, fundo) for c in cores) >= 4.5, (cores, fundo)


def test_codigo_nao_cita_os_logos_antigos():
    antigos = re.compile(r"logo_ave|vocal_pin_base|temas/logo_|gerar_logos")
    achados = []
    for pasta in ("core", "ui", "modules", "tools"):
        for arq in (RAIZ / pasta).rglob("*.py"):
            if antigos.search(arq.read_text(encoding="utf-8")):
                achados.append(str(arq.relative_to(RAIZ)))
    for arq in ("main.py", "ibirder.spec", "instalador_ibirder.iss"):
        linhas = (RAIZ / arq).read_text(encoding="utf-8-sig").splitlines()
        # Exceção: o [InstallDelete] que apaga o ícone antigo numa atualização
        if any(antigos.search(l) for l in linhas if not l.startswith("Type: files;")):
            achados.append(arq)
    assert not achados
    assert not list((RAIZ / "assets").glob("logo_ave*"))
    assert not (RAIZ / "assets" / "vocal_pin_base.png").exists()


def test_pino_do_mapa_e_svg():
    from ui.widgets import map_widget
    html = map_widget.html_base(-30.0, -51.0, 10)
    assert "data:image/svg+xml;base64," in html
    assert "data:image/png;base64,__PIN_AUDIO__" not in map_widget._TEMPLATE


@pytest.mark.parametrize("largura,slogan", [(1340, True), (980, False)])
def test_cabecalho_compacto_com_logo_legivel(app, largura, slogan):
    from PySide6.QtWidgets import QApplication

    from ui.widgets.cabecalho import Cabecalho
    cab = Cabecalho()
    cab.resize(largura, 56)
    cab.show()
    QApplication.processEvents()
    try:
        assert cab.height() <= 56 and cab.maximumHeight() <= 56
        pix = cab.lbl_logo.pixmap()
        assert pix is not None and not pix.isNull()
        assert pix.width() / pix.devicePixelRatio() >= 160
        assert cab.lbl_slogan.isVisible() == slogan
        for botao in (cab.btn_reload, cab.btn_ajuda, cab.btn_config):
            assert botao.accessibleName()  # botão só de ícone precisa de nome para o Narrador
    finally:
        cab.close()
        cab.deleteLater()


def test_instalador_usa_a_marca():
    """Inno Setup: ícone do Setup e imagens do assistente da marca (100% a 250%)."""
    iss = (RAIZ / "instalador_ibirder.iss").read_text(encoding="utf-8-sig")
    assert "SetupIconFile=assets\\marca\\ibirder.ico" in iss
    for chave in ("WizardImageFile", "WizardSmallImageFile"):
        linha = re.search(rf"^{chave}=(.+)$", iss, re.M)
        assert linha, chave
        arquivos = [a.strip() for a in linha.group(1).split(",")]
        assert len(arquivos) == 7  # 100% a 250%: o Inno Setup 6.6+ amplia o assistente a 120%
        for arq in arquivos:
            assert (RAIZ / arq.replace("\\", "/")).is_file(), arq


# Tamanhos do Inno Setup para 100, 125, 150, 175, 200, 225 e 250% (ajuda do WizardImageFile)
TAMANHOS_GRANDE = ["164x314", "192x386", "246x459", "273x556", "328x628", "355x725", "410x797"]
TAMANHOS_PEQUENA = ["55x55", "64x68", "83x80", "92x97", "110x106", "119x123", "138x140"]


def test_instalador_lista_os_sete_tamanhos_das_imagens():
    """Cada escala tem a imagem do seu tamanho exato, para o Inno Setup não esticar nenhuma."""
    from PIL import Image

    iss = (RAIZ / "instalador_ibirder.iss").read_text(encoding="utf-8-sig")
    for chave, prefixo, tamanhos in (
        ("WizardImageFile", "wizard_grande", TAMANHOS_GRANDE),
        ("WizardSmallImageFile", "wizard_pequena", TAMANHOS_PEQUENA),
    ):
        linha = re.search(rf"^{chave}=(.+)$", iss, re.M).group(1)
        esperado = [f"assets\\instalador\\{prefixo}_{t}.bmp" for t in tamanhos]
        assert [a.strip() for a in linha.split(",")] == esperado
        for t in tamanhos:
            largura, altura = (int(n) for n in t.split("x"))
            with Image.open(RAIZ / "assets" / "instalador" / f"{prefixo}_{t}.bmp") as img:
                assert img.size == (largura, altura)


def test_instalador_mostra_boas_vindas_com_o_slogan():
    """Mockup aprovado: tela de Boas-vindas com o painel teal e o slogan no texto."""
    iss = (RAIZ / "instalador_ibirder.iss").read_text(encoding="utf-8-sig")
    assert re.search(r"^DisableWelcomePage=no$", iss, re.M)
    secao = re.search(r"^\[Messages\]$(.*?)(?=^\[|\Z)", iss, re.M | re.S)
    assert secao, "falta a seção [Messages]"
    rotulo2 = re.search(r"^WelcomeLabel2=(.+)$", secao.group(1), re.M)
    assert rotulo2, "falta WelcomeLabel2"
    assert rotulo2.group(1).startswith("Identifique e organize suas fotos de aves.")
    assert "[name/ver]" in rotulo2.group(1)

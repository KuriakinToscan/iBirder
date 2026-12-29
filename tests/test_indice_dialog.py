"""Testes de interface (offscreen) para o Índice de Fotos Processadas e varredura."""
import os

from PIL import Image
import pytest

from core.indice_fotos import IndiceFotos
from core.style_manager import StyleManager


@pytest.fixture(scope="module")
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    inst = QApplication.instance() or QApplication([])
    StyleManager.apply_theme(inst, tema="offwhite", modo="claro")
    return inst


def _xmp(tags):
    itens = "".join(f"<rdf:li>{t}</rdf:li>" for t in tags)
    return (
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description xmlns:lr="http://ns.adobe.com/lightroom/1.0/">'
        f"<lr:hierarchicalSubject><rdf:Bag>{itens}</rdf:Bag></lr:hierarchicalSubject>"
        "</rdf:Description></rdf:RDF></x:xmpmeta>"
    ).encode("utf-8")


def _criar_foto(caminho, tags):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (40, 30), "darkgreen")
    exif = img.getexif()
    exif[0x0110] = "Nikon Z8"
    img.save(caminho, xmp=_xmp(tags), exif=exif.tobytes())
    return caminho


def test_indice_dialog_filtros_exif_e_sinal_abrir(app, tmp_path):
    from PySide6.QtWidgets import QApplication
    from core.leitor_exif import ler_metadados_completos
    from ui.dialogs.indice_dialog import IndiceDialog

    indice = IndiceFotos(tmp_path / "indice.db")
    f1 = _criar_foto(
        tmp_path / "BemTeVi.jpg",
        [
            "iBirder|Taxonomia|ScientificName|Pitangus sulphuratus",
            "iBirder|Taxonomia|CommonName|Bem-te-vi",
            "iBirder|Geografia|City|Curitiba",
            "iBirder|Publicacao|iBirderStamps|ST-123",
            "iBirder|Publicacao|iNaturalist|444555",
        ],
    )
    f2 = _criar_foto(
        tmp_path / "JoaoDeBarro.jpg",
        [
            "iBirder|Taxonomia|ScientificName|Furnarius rufus",
            "iBirder|Taxonomia|CommonName|João-de-barro",
            "iBirder|Geografia|City|Pelotas",
        ],
    )
    indice.upsert_foto(ler_metadados_completos(f1))
    indice.upsert_foto(ler_metadados_completos(f2))

    dlg = IndiceDialog(indice=indice)
    abertos = []
    dlg.abrir_no_ibirder.connect(abertos.append)
    dlg.show()
    QApplication.processEvents()
    try:
        assert dlg.modelo.rowCount() == 2
        assert dlg.arvore_exif.topLevelItemCount() >= 3

        # Filtrar só publicadas no iBirder Stamps
        dlg.combo_stamps.setCurrentIndex(1)
        QApplication.processEvents()
        assert dlg.modelo.rowCount() == 1
        assert "Bem-te-vi" in dlg.lbl_det_especie.text()
        assert "ST-123" in dlg.lbl_pub_stamps.text()

        # Botão "Abrir no iBirder" emite o caminho real da foto selecionada
        dlg.btn_abrir_app.click()
        assert len(abertos) == 1
        assert abertos[0].endswith("BemTeVi.jpg")

        # Filtro de campos EXIF na árvore
        dlg.input_filtro_exif.setText("Nikon Z8")
        visiveis = 0
        for i in range(dlg.arvore_exif.topLevelItemCount()):
            g = dlg.arvore_exif.topLevelItem(i)
            if not g.isHidden():
                visiveis += sum(1 for j in range(g.childCount()) if not g.child(j).isHidden())
        assert visiveis >= 1

        # Troca de tema sem erro
        StyleManager.apply_theme(app, tema="gralha", modo="escuro")
        QApplication.processEvents()
    finally:
        StyleManager.apply_theme(app, tema="offwhite", modo="claro")
        dlg.close()
        dlg.deleteLater()


def test_varredura_pastas_dialog_worker(app, tmp_path):
    from PySide6.QtWidgets import QApplication
    from ui.dialogs.indice_dialog import VarreduraPastasDialog

    indice = IndiceFotos(tmp_path / "indice.db")
    pasta = tmp_path / "acervo"
    _criar_foto(
        pasta / "Sabia.jpg",
        [
            "iBirder|Taxonomia|ScientificName|Turdus rufiventris",
            "iBirder|Taxonomia|CommonName|Sabiá-laranjeira",
            "iBirder|Publicacao|iBirderStamps|ST-77",
        ],
    )
    indice.adicionar_pasta(pasta, incluir_subpastas=True)

    dlg = VarreduraPastasDialog(indice)
    atualizados = []
    dlg.indice_atualizado.connect(lambda: atualizados.append(True))
    dlg.show()
    try:
        dlg._iniciar_varredura()
        assert dlg.worker is not None
        assert dlg.worker.wait(5000)
        QApplication.processEvents()
        assert atualizados == [True]
        assert indice.estatisticas()["total"] == 1
        assert indice.estatisticas()["stamps_publicadas"] == 1
        assert "Varredura concluída" in dlg.lbl_status.text()
    finally:
        dlg.close()
        dlg.deleteLater()


def test_cabecalho_tem_botao_indice_acessivel(app):
    from ui.widgets.cabecalho import Cabecalho

    cab = Cabecalho()
    try:
        assert cab.btn_indice.accessibleName() == "Índice de fotos"
        assert "Ctrl+I" in cab.btn_indice.toolTip()
    finally:
        cab.close()
        cab.deleteLater()

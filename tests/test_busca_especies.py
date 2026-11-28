"""
Busca rápida de espécies (Ctrl+K): catálogo embarcado (eBird + registradas no Brasil) e
o comportamento do Enter no campo com e sem sugestão marcada. Sem rede.
"""
import os

import pytest

from core import catalogo_especies as cat


def test_catalogo_registradas_no_brasil_primeiro():
    especies = cat.carregar()
    assert len(especies) > 10000
    assert especies[0]["no_brasil"]
    primeira_fora = next(i for i, e in enumerate(especies) if not e["no_brasil"])
    assert all(not e["no_brasil"] for e in especies[primeira_fora:])


def test_busca_por_cientifico_ingles_e_sem_acento():
    assert cat.buscar("pitangus")[0]["nome_cientifico"] == "Pitangus sulphuratus"
    assert "Pitangus sulphuratus" in [e["nome_cientifico"] for e in cat.buscar("great kiskadee")]
    # Todas as palavras precisam casar, em qualquer dos dois nomes
    assert [e["nome_cientifico"] for e in cat.buscar("turdus rufiv")][0] == "Turdus rufiventris"
    assert cat.buscar("TURDUS RUFIVENTRIS")[0]["nome_cientifico"] == "Turdus rufiventris"
    assert cat.buscar("p") == []  # menos de 2 letras não busca
    assert len(cat.buscar("a", limite=5)) == 0 and len(cat.buscar("an", limite=5)) == 5


def test_csv_embarcado_tem_nomes_em_portugues():
    """O CSV versionado traz nome popular (iNaturalist pt-BR) para quase todas as espécies."""
    especies = [e for e in cat.carregar() if e["no_brasil"]]
    com_nome = sum(1 for e in especies if e["nome_popular"])
    assert com_nome / len(especies) > 0.95
    assert cat.buscar("joao de barro")[0]["nome_cientifico"] == "Furnarius rufus"
    assert cat.buscar("bem-te-vi")[0]["nome_cientifico"] == "Pitangus sulphuratus"
    assert cat.buscar("sabia")[0]["nome_cientifico"] == "Turdus rufiventris"
    assert cat.resolver_digitado("quero-quero") == ("Vanellus chilensis", [])
    # "Periquito" é alternativo só do periquito-australiano, mas começa dezenas de nomes: lista
    nome, lista = cat.resolver_digitado("periquito")
    assert nome is None and len(lista) > 3 and lista[0]["nome_cientifico"] != "Melopsittacus undulatus"
    # Parcial ("sanhaco" sem complemento) também abre a lista, em vez de virar nome científico
    nome, lista = cat.resolver_digitado("sanhaco")
    assert nome is None and lista[0]["nome_cientifico"] == "Thraupis sayaca"


def test_rotulo():
    assert cat.rotulo({"nome_cientifico": "Pitangus sulphuratus", "nome_ingles": "Great Kiskadee"}) == \
        "Pitangus sulphuratus — Great Kiskadee"
    assert cat.rotulo({"nome_cientifico": "Xus yus", "nome_ingles": ""}) == "Xus yus"


@pytest.fixture
def campo():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtTest")
    from PySide6.QtWidgets import QApplication, QLineEdit
    from ui.widgets.busca_especies import BuscaEspecies
    app = QApplication.instance() or QApplication([])
    buscas = []
    edit = QLineEdit()
    edit.show()
    busca = BuscaEspecies(edit, lambda: buscas.append(edit.text()))
    return app, edit, busca, buscas


def _processar(app, vezes=5):
    for _ in range(vezes):
        app.processEvents()


def test_enter_numa_sugestao_busca_so_a_sugestao(campo):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    app, edit, busca, buscas = campo
    edit.setFocus()
    QTest.keyClicks(edit, "kiskad")
    _processar(app)
    assert busca.popup().isVisible()
    QTest.keyClick(busca.popup(), Qt.Key_Down)
    QTest.keyClick(busca.popup(), Qt.Key_Return)
    _processar(app)
    # Uma busca só, já com o nome científico (antes do ajuste, "kiskad" também era buscado)
    assert len(buscas) == 1 and buscas[0] in ("Philohydor lictor", "Pitangus sulphuratus")
    assert edit.text() == buscas[0]


def test_enter_sem_sugestao_marcada_busca_o_texto(campo):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    app, edit, busca, buscas = campo
    edit.setFocus()
    QTest.keyClicks(edit, "Pitangus sulphuratus")
    _processar(app)
    QTest.keyClick(edit, Qt.Key_Return)
    _processar(app)
    assert buscas == ["Pitangus sulphuratus"]


# ------------------------------------------------------------ nome popular em português

CSV_TESTE = """nome_cientifico,inat_id,observacoes,nome_popular,nomes_alternativos
Furnarius rufus,8790,9000,João-de-barro,Forneiro|Joaninha
Pitangus sulphuratus,9071,20000,Bem-te-vi,
Turdus rufiventris,12759,15000,Sabiá-laranjeira,
Turdus leucomelas,12744,8000,Sabiá-barranco,
Turdus amaurochalinus,12741,6000,Sabiá-poca,
Thraupis sayaca,9786,7000,Sanhaço-cinzento,Sanhaço
Thraupis palmarum,9787,5000,Sanhaço-do-coqueiro,Sanhaço
"""


@pytest.fixture
def catalogo_pt(tmp_path, monkeypatch):
    """Catálogo com um CSV do Brasil pequeno e conhecido (independe do CSV versionado)."""
    csv_teste = tmp_path / "aves_registradas_brasil.csv"
    csv_teste.write_text(CSV_TESTE, encoding="utf-8")
    monkeypatch.setattr(cat, "CSV_BRASIL", csv_teste)
    monkeypatch.setattr(cat, "_catalogo", None)
    monkeypatch.setattr(cat, "_indices", None)
    yield cat
    cat._catalogo = None
    cat._indices = None


def _nomes(lista):
    return [e["nome_cientifico"] for e in lista]


def test_busca_por_nome_popular_sem_acento_caixa_ou_hifen(catalogo_pt):
    for texto in ("joão-de-barro", "JOAO DE BARRO", "joao de barro", "barro", "forneiro"):
        assert _nomes(catalogo_pt.buscar(texto))[0] == "Furnarius rufus", texto
    assert _nomes(catalogo_pt.buscar("bem te vi"))[0] == "Pitangus sulphuratus"


def test_ranking_por_observacoes_no_brasil(catalogo_pt):
    assert _nomes(catalogo_pt.buscar("sabia"))[:3] == [
        "Turdus rufiventris", "Turdus leucomelas", "Turdus amaurochalinus"]
    # Nome igual vem antes de "começa com"
    assert _nomes(catalogo_pt.buscar("sabia poca"))[0] == "Turdus amaurochalinus"


def test_cientifico_e_ingles_continuam(catalogo_pt):
    assert _nomes(catalogo_pt.buscar("pitangus"))[0] == "Pitangus sulphuratus"
    assert "Pitangus sulphuratus" in _nomes(catalogo_pt.buscar("great kiskadee"))


def test_rotulo_com_nome_popular(catalogo_pt):
    joao = catalogo_pt.obter("Furnarius rufus")
    bemtevi = catalogo_pt.obter("Pitangus sulphuratus")
    assert catalogo_pt.rotulo(joao) == "Furnarius rufus — João-de-barro"
    assert catalogo_pt.rotulo(joao, "forneiro") == "Furnarius rufus — João-de-barro (Forneiro)"
    assert catalogo_pt.rotulo(bemtevi, "kiskadee") == "Pitangus sulphuratus — Bem-te-vi (Great Kiskadee)"
    assert catalogo_pt.rotulo(bemtevi, "bem-te-vi") == "Pitangus sulphuratus — Bem-te-vi"
    # Sem nome em português: o inglês, como antes
    assert catalogo_pt.rotulo(catalogo_pt.obter("Haemorhous cassinii")) == "Haemorhous cassinii — Cassin's Finch"


def test_resolver_digitado(catalogo_pt):
    assert catalogo_pt.resolver_digitado("Bem-te-vi") == ("Pitangus sulphuratus", [])
    assert catalogo_pt.resolver_digitado("forneiro") == ("Furnarius rufus", [])
    assert catalogo_pt.resolver_digitado("Great Kiskadee") == ("Pitangus sulphuratus", [])
    assert catalogo_pt.resolver_digitado("turdus rufiventris") == ("Turdus rufiventris", [])
    nome, ambiguas = catalogo_pt.resolver_digitado("sanhaço")
    assert nome is None and _nomes(ambiguas) == ["Thraupis sayaca", "Thraupis palmarum"]
    # Desconhecido ou só gênero: segue como antes (texto vira nome científico)
    assert catalogo_pt.resolver_digitado("Xus yus") == (None, [])
    assert catalogo_pt.resolver_digitado("Sporophila sp.") == (None, [])


def test_resolver_nome_da_nuvem_nao_aceita_portugues(catalogo_pt):
    assert catalogo_pt.resolver_nome("Bem-te-vi") is None
    assert catalogo_pt.resolver_nome("Great Kiskadee") == "Pitangus sulphuratus"


def test_enter_com_nome_popular_busca_o_cientifico(catalogo_pt, campo):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    app, edit, busca, buscas = campo
    edit.setFocus()
    QTest.keyClicks(edit, "bem-te-vi")
    _processar(app)
    busca.popup().hide()
    QTest.keyClick(edit, Qt.Key_Return)
    _processar(app)
    assert buscas == ["Pitangus sulphuratus"] and edit.text() == "Pitangus sulphuratus"


def test_nome_ambiguo_abre_a_lista_e_nao_busca(catalogo_pt, campo):
    app, edit, busca, buscas = campo
    avisos = []
    busca._avisar = avisos.append
    edit.setText("Sanhaço")
    busca.buscar_texto()
    _processar(app)
    assert buscas == []
    assert busca.popup().isVisible()
    assert busca._modelo.stringList() == ["Thraupis sayaca — Sanhaço-cinzento",
                                          "Thraupis palmarum — Sanhaço-do-coqueiro"]
    assert avisos and "Sanhaço" in avisos[0]

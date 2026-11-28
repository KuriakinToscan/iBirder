"""Identificação ao menor táxon (modules/step1_identity/hierarquia.py): soma por rank e decisão."""
import numpy as np
import pytest

from modules.step1_identity import hierarquia as h

LINHAS = [
    ("Sporophila caerulescens", "Thraupidae", "Passeriformes"),
    ("Sporophila angolensis", "Thraupidae", "Passeriformes"),
    ("Sporophila lineola", "Thraupidae", "Passeriformes"),
    ("Thraupis sayaca", "Thraupidae", "Passeriformes"),
    ("Turdus rufiventris", "Turdidae", "Passeriformes"),
    ("Turdus amaurochalinus", "Turdidae", "Passeriformes"),
    ("Pitangus sulphuratus", "Tyrannidae", "Passeriformes"),
    ("Vanellus chilensis", "Charadriidae", "Charadriiformes"),
]


@pytest.fixture
def tax():
    return h.Taxonomia(LINHAS)


def test_taxons_e_sinonimo_herda_do_genero(tax):
    assert tax.taxons("Turdus rufiventris juensis") == {
        "especie": "Turdus rufiventris", "genero": "Turdus", "familia": "Turdidae", "ordem": "Passeriformes"}
    # Fora do eBird: herda família e ordem do gênero
    assert tax.taxons("Sporophila frontalis")["familia"] == "Thraupidae"
    assert tax.taxons("Inexistens avis") == {"especie": "Inexistens avis", "genero": "Inexistens",
                                             "familia": None, "ordem": None}


def test_reescalar():
    p = np.array([0.6, 0.3, 0.1, 0.0])
    assert np.allclose(h.reescalar(p, 1.0), p)
    achatada = h.reescalar(p, 2.0)
    assert achatada.sum() == pytest.approx(1.0) and achatada[0] < 0.6 and achatada[3] == 0.0
    assert np.allclose(achatada[:3], np.sqrt(p[:3]) / np.sqrt(p[:3]).sum())
    assert h.reescalar(p, 0.5)[0] > 0.6
    with pytest.raises(ValueError):
        h.reescalar(p, 0)


def test_agregar_soma_por_genero_e_familia(tax):
    nomes = ["Sporophila caerulescens", "Sporophila angolensis", "Thraupis sayaca", "Turdus rufiventris"]
    probs = [0.35, 0.30, 0.15, 0.20]
    generos = h.agregar(nomes, probs, tax, "genero")
    assert [g for g, _ in generos] == ["Sporophila", "Turdus", "Thraupis"]
    assert [p for _, p in generos] == pytest.approx([0.65, 0.20, 0.15])
    familias = dict(h.agregar(nomes, probs, tax, "familia"))
    assert familias["Thraupidae"] == pytest.approx(0.80) and familias["Turdidae"] == pytest.approx(0.20)
    assert h.agregar(nomes, probs, tax, "especie")[0] == ("Sporophila caerulescens", 0.35)


def test_decidir_rebaixa_para_o_genero(tax):
    nomes = ["Sporophila caerulescens", "Sporophila angolensis", "Sporophila lineola", "Turdus rufiventris"]
    limiares = {"especie": 0.90, "genero": 0.85, "familia": 0.90, "ordem": 0.95}
    # Espécie segura
    assert h.decidir(nomes, [0.95, 0.02, 0.01, 0.02], tax, limiares) == h.Decisao(
        "especie", "Sporophila caerulescens", pytest.approx(0.95))
    # Espécie indefinida, gênero claro
    d = h.decidir(nomes, [0.40, 0.30, 0.25, 0.05], tax, limiares)
    assert d.rank == "genero" and d.nome == "Sporophila" and d.probabilidade == pytest.approx(0.95)
    # Nem gênero nem família: ordem (todos Passeriformes)
    d = h.decidir(["Turdus rufiventris", "Sporophila lineola", "Pitangus sulphuratus"], [0.4, 0.3, 0.3], tax, limiares)
    assert d.rank == "ordem" and d.nome == "Passeriformes"
    # Rank sem limiar é pulado; nada passa = inconclusiva
    assert h.decidir(nomes, [0.40, 0.30, 0.25, 0.05], tax, {"especie": 0.9, "genero": None}) is None


def test_melhores_por_rank_com_temperatura(tax):
    nomes = ["Turdus rufiventris", "Sporophila caerulescens", "Sporophila angolensis", "Sporophila lineola"]
    probs = [0.4, 0.2, 0.2, 0.2]
    assert h.melhores_por_rank(nomes, probs, tax)["genero"].nome == "Sporophila"
    # Muito pontuda, a massa vai para o top-1 e o gênero dele vence
    assert h.melhores_por_rank(nomes, probs, tax, temperatura=0.2)["genero"].nome == "Turdus"


def test_taxonomia_embarcada():
    tax = h.taxonomia_embarcada()
    assert tax.taxons("Furnarius rufus") == {"especie": "Furnarius rufus", "genero": "Furnarius",
                                             "familia": "Furnariidae", "ordem": "Passeriformes"}
    codigos = tax.codigos(["Furnarius rufus", "Turdus rufiventris", "Furnarius figulus"])
    assert codigos["genero"][0] == codigos["genero"][2] != codigos["genero"][1]

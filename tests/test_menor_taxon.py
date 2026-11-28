"""
Identificação ao menor táxon no app: decisão local (id_worker), ancestral comum do iNaturalist,
orquestrador sem fichas de espécie, gravação (EXIF, nome do arquivo) e publicação.
"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtCore = pytest.importorskip("PySide6.QtCore")

from modules.step1_identity import hierarquia as h  # noqa: E402
from modules.step1_identity import id_worker  # noqa: E402

SPOROPHILA = [("Sporophila caerulescens", 0.40), ("Sporophila lineola", 0.30), ("Sporophila nigricollis", 0.22),
              ("Volatinia jacarina", 0.05), ("Turdus rufiventris", 0.03)]


@pytest.mark.parametrize("nome, rank", [
    ("Sporophila caerulescens", "especie"), ("Turdus rufiventris juensis", "especie"),
    ("Sporophila", "genero"), ("Sporophila sp.", "genero"), ("Thraupidae", "familia"),
    ("Passeriformes", "ordem"),
])
def test_rank_por_nome(nome, rank):
    assert h.rank_por_nome(nome) == rank


def test_rotulo_e_superiores():
    assert h.rotulo_taxon("Sporophila") == "Sporophila sp."
    assert h.rotulo_taxon("Thraupidae") == "Thraupidae (família)"
    assert h.rotulo_taxon("Furnarius rufus") == "Furnarius rufus"
    assert h.nome_do_taxon("Sporophila sp.") == "Sporophila"
    tax = h.taxonomia_embarcada()
    assert tax.superiores("Sporophila") == {"genero": "Sporophila", "familia": "Thraupidae", "ordem": "Passeriformes"}
    assert tax.superiores("Thraupidae")["ordem"] == "Passeriformes"


def test_limiares_do_config():
    limiares, t, ligado = id_worker.limiares_do_config({})
    assert limiares == h.LIMIARES_PADRAO and t == h.TEMPERATURA_PADRAO and ligado
    limiares, t, ligado = id_worker.limiares_do_config(
        {"ia_limiares_rank": {"genero": 0.8, "ordem": None, "familia": "x"}, "ia_temperatura": -1,
         "ia_menor_taxon": False})
    assert limiares["genero"] == 0.8 and limiares["ordem"] is None
    assert limiares["familia"] == h.LIMIARES_PADRAO["familia"] and t == h.TEMPERATURA_PADRAO and not ligado


def test_resultado_local_rebaixa_para_o_genero():
    r = id_worker.resultado_local(SPOROPHILA, {})
    assert r["rank"] == "genero" and r["nome_cientifico"] == "Sporophila" and r["rotulo_taxon"] == "Sporophila sp."
    assert r["familia"] == "Thraupidae" and r["ordem"] == "Passeriformes"
    assert r["confianca"] == pytest.approx(0.92)
    # Candidatas: só espécies do gênero proposto
    assert [c["nome_cientifico"] for c in r["top3"]] == [n for n, _ in SPOROPHILA[:3]]
    assert "Sporophila sp." in r["aviso_sugestao"] and r["status_msg"] == "Nível de gênero"


def test_resultado_local_especie_e_inconclusiva_como_antes():
    especie = id_worker.resultado_local([("Furnarius rufus", 0.95), ("Furnarius figulus", 0.05)], {})
    assert especie["rank"] == "especie" and especie["nome_cientifico"] == "Furnarius rufus"
    # Nada seguro acima de espécie: sugestão local a partir de 0,30, inconclusiva abaixo
    misturado = [("Furnarius rufus", 0.40), ("Vanellus chilensis", 0.35), ("Pitangus sulphuratus", 0.25)]
    assert id_worker.resultado_local(misturado, {})["status_msg"] == "Sugestão local"
    baixo = [("Furnarius rufus", 0.2), ("Vanellus chilensis", 0.2)] + [(f"Avis n{i}", 0.1) for i in range(6)]
    assert id_worker.resultado_local(baixo, {})["status_msg"] == "Baixa confiança"
    # Desligado no config: comportamento da v1.6
    assert id_worker.resultado_local(SPOROPHILA, {"ia_menor_taxon": False})["nome_cientifico"] == "Sporophila caerulescens"


def _inat(resultados, ancestral=None):
    data = {"results": [{"taxon": {"name": n, "iconic_taxon_name": "Aves"}, "vision_score": s} for n, s in resultados]}
    if ancestral:
        nome, rank, score = ancestral
        data["common_ancestor"] = {"score": score, "taxon": {"name": nome, "rank": rank, "iconic_taxon_name": "Aves"}}
    return data


def test_inat_usa_o_ancestral_comum_quando_a_especie_e_incerta():
    r = id_worker.interpretar_resposta_inat(_inat(
        [("Sporophila caerulescens", 35.0), ("Sporophila lineola", 30.0)], ("Sporophila", "genus", 91.0)))
    assert r["rank"] == "genero" and r["nome_cientifico"] == "Sporophila" and r["confianca"] == pytest.approx(0.91)
    assert r["modelo_ia"] == "iNaturalist API (Nuvem)"
    assert [c["nome_cientifico"] for c in r["top3"]] == ["Sporophila caerulescens", "Sporophila lineola"]
    # Espécie segura: o ancestral é ignorado
    r = id_worker.interpretar_resposta_inat(_inat([("Sporophila caerulescens", 85.0)], ("Sporophila", "genus", 95.0)))
    assert r["rank"] == "especie" and r["nome_cientifico"] == "Sporophila caerulescens"
    # Ancestral fraco, ou rank sem suporte (subfamília): fica a espécie
    r = id_worker.interpretar_resposta_inat(_inat([("Sporophila caerulescens", 35.0)], ("Sporophila", "genus", 50.0)))
    assert r["rank"] == "especie"
    r = id_worker.interpretar_resposta_inat(_inat([("Sporophila caerulescens", 35.0)], ("Sporophilinae", "subfamily", 95.0)))
    assert r["rank"] == "especie"


def test_exif_com_genero():
    from modules.step6_persistence.exif_manager import EXIFManager
    dados = {"nome_cientifico": "Sporophila", "rank": "genero", "familia": "Thraupidae", "ordem": "Passeriformes",
             "classe": "Aves", "iucn_status": "Não se aplica (identificação acima de espécie)"}
    cmds = EXIFManager()._gerar_comandos(dados, {})
    assert "-XMP-dwc:TaxonScientificName=Sporophila" in cmds
    assert "-XMP-dwc:TaxonRank=genus" in cmds and "-XMP-dwc:IdentificationQualifier=sp." in cmds
    assert "-XMP-dwc:TaxonGenus=Sporophila" in cmds and "-XPTitle=Sporophila sp." in cmds
    assert not any("IUCN" in c for c in cmds)


def test_exif_com_familia_e_especie():
    from modules.step6_persistence.exif_manager import EXIFManager
    cmds = EXIFManager()._gerar_comandos({"nome_cientifico": "Thraupidae", "familia": "Thraupidae"}, {})
    assert "-XMP-dwc:TaxonRank=family" in cmds and not any(c.startswith("-XMP-dwc:TaxonGenus") for c in cmds)
    cmds = EXIFManager()._gerar_comandos({"nome_cientifico": "Pitangus sulphuratus"}, {})
    assert "-XMP-dwc:TaxonRank=species" in cmds and "-XMP-dwc:IdentificationQualifier=" in cmds


def test_nome_do_arquivo_com_genero():
    from datetime import datetime
    from core import nome_arquivo
    dados = {"nome_cientifico": "Sporophila", "rank": "genero", "nome_comum": ""}
    data = datetime(2026, 11, 28)
    assert nome_arquivo.sugerir_nome(dados, data) == "SporophilaSp_20261128"
    assert nome_arquivo.sugerir_nome(dados, data, "cientifico_data") == "SporophilaSp_20261128"
    assert nome_arquivo.sugerir_nome({"nome_cientifico": "Thraupidae"}, data, "cientifico_data") == "Thraupidae_20261128"
    assert nome_arquivo.sugerir_nome({"nome_cientifico": "Identificação Inconclusiva"}, data) is None


def test_geoprivacidade_de_genero_com_especie_ameacada():
    from modules.step7_publicacao.inat_publicador import sugerir_geoprivacidade
    geo, motivo = sugerir_geoprivacidade("Sporophila")
    assert geo == "obscured" and motivo.startswith("o gênero Sporophila inclui espécie sensível")
    assert sugerir_geoprivacidade("Furnarius") == ("open", "")


def test_busca_aceita_genero_e_familia():
    from core import catalogo_especies
    achados = catalogo_especies.buscar_taxons_superiores("sporoph")
    assert achados[0]["nome_cientifico"] == "Sporophila" and achados[0]["rank"] == "genero"
    assert catalogo_especies.rotulo_taxon_superior(achados[0]).startswith("Sporophila sp. — gênero (")
    assert any(t["nome_cientifico"] == "Thraupidae" for t in catalogo_especies.buscar_taxons_superiores("thraupid"))
    assert catalogo_especies.buscar_taxons_superiores("s") == []


@pytest.fixture
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_orquestrador_com_genero_nao_busca_fichas_de_especie(app, monkeypatch):
    from core import orchestrator as orq_mod
    from core.session_logger import SessionLogger
    iniciadas = []
    monkeypatch.setattr(orq_mod.Orchestrator, "start_step2_biology", lambda self, s: iniciadas.append(("wiki", s)))
    monkeypatch.setattr(orq_mod.Orchestrator, "start_step5_taxonomy", lambda self, s: iniciadas.append(("tax", s)))
    monkeypatch.setattr(orq_mod, "IUCNWorker", lambda *a, **k: (_ for _ in ()).throw(AssertionError("IUCN")))
    sl = SessionLogger()
    orq = orq_mod.Orchestrator(sl)
    recebidos = {}
    orq.step2_wiki_concluida.connect(lambda r: recebidos.setdefault("wiki", r))
    orq.step3_iucn_concluida.connect(lambda r: recebidos.setdefault("iucn", r))
    orq.step3_conservacao_concluida.connect(lambda r: recebidos.setdefault("cons", r))
    orq.step5_ebird_concluido.connect(lambda r: recebidos.setdefault("tax", r))
    orq._on_step1_finished(id_worker.resultado_local(SPOROPHILA, {}))
    assert iniciadas == []
    assert recebidos["wiki"]["rotulo_taxon"] == "Sporophila sp." and recebidos["tax"]["familia"] == "Thraupidae"
    assert recebidos["iucn"]["iucn_status"].startswith("Não se aplica")
    assert recebidos["cons"]["categoria_icmbio"] is None
    registro = sl.buffer[-1]
    assert registro["rank"] == "genero" and registro["nome_cientifico"] == "Sporophila"
    assert registro["familia"] == "Thraupidae"
    # Busca manual de uma espécie depois do gênero: volta ao fluxo completo
    monkeypatch.setattr(orq_mod.Orchestrator, "start_step3_geography", lambda self, s: iniciadas.append(("geo", s)))
    orq.start_cascade_from_step2("Sporophila caerulescens")
    assert ("wiki", "Sporophila caerulescens") in iniciadas and sl.buffer[-1]["rank"] == "especie"
    orq.encerrar()
    sl.limpar_sessao()

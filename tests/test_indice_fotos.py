"""Testes do banco SQLite de índice de fotos processadas (core/indice_fotos.py)."""
from pathlib import Path

from core.indice_fotos import IndiceFotos, normalizar_caminho


def _meta(caminho, comum="Bem-te-vi", cientifico="Pitangus sulphuratus", **extra):
    base = {
        "caminho": str(caminho),
        "nome_arquivo": Path(caminho).name,
        "nome_original": "IMG_0001.JPG",
        "tamanho_bytes": 12345,
        "mtime_ns": 1000,
        "nome_cientifico": cientifico,
        "nome_comum": comum,
        "municipio": "Porto Alegre",
        "estado": "Rio Grande do Sul",
        "bioma": "Pampa",
        "data_captura": "2026-10-16 08:00:00",
        "processado_em": "2026-10-16 14:00",
        "versao_ibirder": "1.6",
        "publicado_stamps": False,
        "stamps_id": "",
        "stamps_detalhe": "",
        "publicado_inat": False,
        "inat_id": "",
        "camera": "Canon EOS R7",
        "lente": "RF 100-400mm",
        "exif_grupos": {
            "EXIF completo": {"ISO": "400", "LensModel": "RF 100-400mm"},
            "Espécie e iBirder": {"Nome comum": comum},
        },
    }
    base.update(extra)
    return base


def test_upsert_busca_filtros_stamps_e_estatisticas(tmp_path):
    indice = IndiceFotos(tmp_path / "indice.db")
    p1 = tmp_path / "BemTeVi.jpg"
    p2 = tmp_path / "Sabia.jpg"

    indice.upsert_foto(_meta(p1, publicado_stamps=True, stamps_id="ST-10"))
    indice.upsert_foto(
        _meta(
            p2,
            comum="Sabiá-laranjeira",
            cientifico="Turdus rufiventris",
            municipio="Gramado",
            publicado_stamps=False,
            publicado_inat=True,
            inat_id="555111",
            exif_grupos={"EXIF completo": {"Artist": "Kuriakin"}},
        )
    )

    stats = indice.estatisticas()
    assert stats == {
        "total": 2,
        "especies": 2,
        "stamps_publicadas": 1,
        "stamps_pendentes": 1,
        "inat_publicadas": 1,
        "ausentes": 0,
    }

    assert len(indice.buscar(filtro_stamps="publicadas")) == 1
    assert indice.buscar(filtro_stamps="publicadas")[0]["stamps_id"] == "ST-10"
    assert len(indice.buscar(filtro_stamps="pendentes")) == 1

    # Busca encontra valores dentro do EXIF JSON completo
    achados = indice.buscar(texto="Kuriakin")
    assert len(achados) == 1
    assert achados[0]["nome_cientifico"] == "Turdus rufiventris"

    detalhe = indice.obter_por_id(achados[0]["id"])
    assert detalhe["exif_grupos"]["EXIF completo"]["Artist"] == "Kuriakin"


def test_renomeacao_e_ausentes_e_exportar_csv(tmp_path):
    indice = IndiceFotos(tmp_path / "indice.db")
    antigo = tmp_path / "IMG_1.jpg"
    novo = tmp_path / "BemTeVi_20261016.jpg"
    indice.upsert_foto(_meta(antigo))

    assert indice.registrar_renomeacao(antigo, novo) is True
    assert indice.obter_por_caminho(antigo) is None
    reg = indice.obter_por_caminho(novo)
    assert reg is not None and reg["nome_arquivo"] == "BemTeVi_20261016.jpg"

    # Marca ausente quando não encontrado na pasta
    marcadas = indice.marcar_ausentes_na_pasta(tmp_path, set(), incluir_subpastas=True)
    assert marcadas == 1
    assert len(indice.buscar(filtro_arquivo="ausentes")) == 1

    csv_path = tmp_path / "export.csv"
    qtd = indice.exportar_csv(csv_path)
    assert qtd == 1
    conteudo = csv_path.read_text(encoding="utf-8-sig")
    assert "Publicado no iBirder Stamps" in conteudo
    assert "BemTeVi_20261016.jpg" in conteudo

    assert indice.limpar_ausentes() == 1
    assert indice.estatisticas()["total"] == 0


def test_banco_corrompido_e_recriado_preservando_copia(tmp_path):
    db = tmp_path / "indice_fotos.db"
    db.write_bytes(b"arquivo totalmente corrompido")
    indice = IndiceFotos(db)
    indice.inicializar()
    assert (tmp_path / "indice_fotos.db.corrompido").exists()
    assert indice.estatisticas()["total"] == 0


def test_pastas_salvas_crud(tmp_path):
    indice = IndiceFotos(tmp_path / "indice.db")
    pasta = tmp_path / "aves"
    pasta.mkdir()
    norm = indice.adicionar_pasta(pasta, incluir_subpastas=True)
    assert norm == normalizar_caminho(pasta)
    indice.atualizar_pasta_varredura(pasta, 12)
    lista = indice.listar_pastas()
    assert len(lista) == 1
    assert lista[0]["ultimo_total_processadas"] == 12
    assert lista[0]["ultima_varredura"] != ""
    assert indice.remover_pasta(pasta) is True
    assert indice.listar_pastas() == []

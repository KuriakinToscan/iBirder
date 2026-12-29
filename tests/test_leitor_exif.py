"""Testes do extrator completo de EXIF/XMP e detecção de publicação no iBirder Stamps."""
from datetime import datetime

from PIL import Image

from core.leitor_exif import ler_metadados_completos
from modules.step6_persistence import registro_ibirder as reg
from modules.step6_persistence.exif_manager import EXIFManager


def _xmp(tags, attrs="", extras=""):
    itens = "".join(f"<rdf:li>{t}</rdf:li>" for t in tags)
    return (
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description xmlns:lr="http://ns.adobe.com/lightroom/1.0/" '
        'xmlns:dwc="http://rs.tdwg.org/dwc/terms/" '
        'xmlns:xmpMM="http://ns.adobe.com/xap/1.0/mm/" '
        f'xmlns:ibirder="https://ibirder.org/ns/1.0/" {attrs}>'
        f"<lr:hierarchicalSubject><rdf:Bag>{itens}</rdf:Bag></lr:hierarchicalSubject>"
        f"{extras}"
        "</rdf:Description></rdf:RDF></x:xmpmeta>"
    ).encode("utf-8")


def _criar_foto(caminho, tags=None, exif_dict=None, attrs="", extras=""):
    img = Image.new("RGB", (64, 48), "teal")
    kwargs = {}
    if tags is not None or attrs or extras:
        kwargs["xmp"] = _xmp(tags or [], attrs=attrs, extras=extras)
    if exif_dict:
        exif = img.getexif()
        for k, v in exif_dict.items():
            exif[k] = v
        kwargs["exif"] = exif.tobytes()
    img.save(caminho, **kwargs)
    return caminho


def test_foto_sem_registro_retorna_none_quando_apenas_processadas(tmp_path):
    arq = _criar_foto(tmp_path / "crua.jpg")
    assert ler_metadados_completos(arq, apenas_processadas=True) is None
    completo = ler_metadados_completos(arq, apenas_processadas=False)
    assert completo is not None
    assert completo["processada"] is False
    assert completo["publicado_stamps"] is False
    assert completo["exif_grupos"]["Arquivo"]["Dimensões"] == "64 × 48 px"


def test_leitura_completa_ibirder_exif_camera_e_publicacoes(tmp_path):
    arq = _criar_foto(
        tmp_path / "BemTeVi_20261016.jpg",
        tags=[
            "iBirder|Taxonomia|ScientificName|Pitangus sulphuratus",
            "iBirder|Taxonomia|CommonName|Bem-te-vi",
            "iBirder|Taxonomia|EnglishName|Great Kiskadee",
            "iBirder|Taxonomia|Family|Tyrannidae",
            "iBirder|Taxonomia|Order|Passeriformes",
            "iBirder|Taxonomia|Genus|Pitangus",
            "iBirder|Taxonomia|Rank|species",
            "iBirder|Geografia|Country|Brasil",
            "iBirder|Geografia|State|Rio Grande do Sul",
            "iBirder|Geografia|City|Porto Alegre",
            "iBirder|Geografia|Biome|Pampa",
            "iBirder|Conservacao|IUCN|Pouco Preocupante (LC)",
            "iBirder|Registro|Data|2026-10-16 14:20",
            "iBirder|Registro|Versao|1.6",
            "iBirder|Publicacao|iNaturalist|987654",
            "iBirder|Publicacao|iBirderStamps|ST-2026-042",
        ],
        attrs='xmpMM:PreservedFileName="IMG_1020.JPG" dwc:TaxonScientificName="Pitangus sulphuratus"',
        exif_dict={
            0x010F: "Canon",
            0x0110: "Canon EOS R7",
            0x0132: "2026:10:16 08:15:30",
            0x9C9B: "Bem-te-vi (Pitangus sulphuratus)".encode("utf-16-le"),
        },
    )
    meta = ler_metadados_completos(arq, apenas_processadas=True)
    assert meta is not None
    assert meta["processada"] is True
    assert meta["nome_cientifico"] == "Pitangus sulphuratus"
    assert meta["nome_comum"] == "Bem-te-vi"
    assert meta["nome_original"] == "IMG_1020.JPG"
    assert meta["municipio"] == "Porto Alegre"
    assert meta["bioma"] == "Pampa"
    assert meta["camera"] == "Canon EOS R7"
    assert meta["data_captura"] == "2026-10-16 08:15:30"
    assert meta["processado_em"] == "2026-10-16 14:20"
    assert meta["versao_ibirder"] == "1.6"
    assert meta["publicado_inat"] is True
    assert meta["inat_id"] == "987654"
    assert meta["publicado_stamps"] is True
    assert meta["stamps_id"] == "ST-2026-042"

    grupos = meta["exif_grupos"]
    assert "Espécie e iBirder" in grupos
    assert "Publicações" in grupos
    assert "EXIF completo" in grupos
    assert "XMP e Darwin Core" in grupos
    assert grupos["EXIF completo"]["XPTitle"] == "Bem-te-vi (Pitangus sulphuratus)"
    assert grupos["XMP e Darwin Core"]["dwc:TaxonScientificName"] == "Pitangus sulphuratus"


def test_deteccao_variacoes_ibirder_stamps(tmp_path):
    # 1) Tag hierárquica sem ID (3 partes)
    arq1 = _criar_foto(
        tmp_path / "f1.jpg",
        tags=["iBirder|Taxonomia|ScientificName|Turdus rufiventris", "iBirder|Publicacao|iBirderStamps"],
    )
    m1 = ler_metadados_completos(arq1)
    assert m1["publicado_stamps"] is True
    assert m1["stamps_id"] == ""

    # 2) Atributo XMP dedicado do Stamps
    arq2 = _criar_foto(
        tmp_path / "f2.jpg",
        tags=["iBirder|Taxonomia|ScientificName|Turdus rufiventris"],
        attrs='ibirder:StampsId="stamp-99"',
    )
    m2 = ler_metadados_completos(arq2)
    assert m2["publicado_stamps"] is True
    assert m2["stamps_id"] == "stamp-99"

    # 3) Elemento XMP falso explícito não deve marcar publicado
    arq3 = _criar_foto(
        tmp_path / "f3.jpg",
        tags=["iBirder|Taxonomia|ScientificName|Turdus rufiventris"],
        attrs='ibirder:StampsPublished="false"',
    )
    m3 = ler_metadados_completos(arq3)
    assert m3["publicado_stamps"] is False

    # 4) Palavra-chave XPKeywords contendo iBirderStamps
    arq4 = _criar_foto(
        tmp_path / "f4.jpg",
        tags=["iBirder|Taxonomia|ScientificName|Turdus rufiventris"],
        exif_dict={0x9C9E: "iBirder; iBirderStamps:abc123".encode("utf-16-le")},
    )
    m4 = ler_metadados_completos(arq4)
    assert m4["publicado_stamps"] is True
    assert m4["stamps_id"] == "abc123"


def test_reprocessar_preserva_tag_publicacao_stamps():
    anterior = {
        "tags": [
            "iBirder|Taxonomia|CommonName|Sabiá",
            "iBirder|Publicacao|iBirderStamps|ST-77",
        ],
        "dados": {("Taxonomia", "CommonName"): "Sabiá", ("Publicacao", "iBirderStamps"): "ST-77"},
    }
    cmds = EXIFManager()._gerar_comandos(
        {"nome_cientifico": "Turdus rufiventris", "nome_comum": "Sabiá-laranjeira"},
        {},
        registro_anterior=anterior,
        agora=datetime(2026, 10, 20, 10, 0),
    )
    assert not any("iBirderStamps" in c and "-=" in c for c in cmds)


def test_resumo_legivel_inclui_rotulo_stamps():
    r = {
        "dados": {
            ("Taxonomia", "CommonName"): "Sabiá-laranjeira",
            ("Publicacao", "iBirderStamps"): "ST-01",
        }
    }
    grupos = dict(reg.resumo_legivel(r))
    assert ("Publicado no iBirder Stamps", "ST-01") in grupos["Publicação"]


def test_arquivo_corrompido_retorna_none(tmp_path):
    quebrado = tmp_path / "quebrado.jpg"
    quebrado.write_bytes(b"nao e uma imagem")
    assert ler_metadados_completos(quebrado) is None


def test_exif_manager_gera_e_preserva_foto_uid(tmp_path):
    # Primeira gravação gera UUID automaticamente
    cmds1 = EXIFManager()._gerar_comandos({"nome_cientifico": "Pitangus sulphuratus"}, {})
    tags_id = [c for c in cmds1 if "HierarchicalSubject+=iBirder|Arquivo|Id|" in c]
    assert len(tags_id) >= 1
    uid = tags_id[0].split("|")[-1]
    assert len(uid) >= 32

    # Reprocessamento preserva o mesmo UUID sem removê-lo
    anterior = {
        "tags": [f"iBirder|Arquivo|Id|{uid}", "iBirder|Taxonomia|CommonName|Antigo"],
        "dados": {("Arquivo", "Id"): uid, ("Taxonomia", "CommonName"): "Antigo"},
        "foto_uid": uid,
    }
    cmds2 = EXIFManager()._gerar_comandos(
        {"nome_cientifico": "Pitangus sulphuratus", "nome_comum": "Bem-te-vi"},
        {},
        registro_anterior=anterior,
    )
    tags_id2 = [c for c in cmds2 if "HierarchicalSubject+=iBirder|Arquivo|Id|" in c]
    assert tags_id2
    assert all(c.endswith(f"|{uid}") for c in tags_id2)

    # Leitor extrai foto_uid e hash_arquivo
    arq = _criar_foto(
        tmp_path / "com_uid.jpg",
        tags=[
            "iBirder|Taxonomia|ScientificName|Pitangus sulphuratus",
            f"iBirder|Arquivo|Id|{uid}",
        ],
    )
    meta = ler_metadados_completos(arq)
    assert meta["foto_uid"] == uid
    assert len(meta["hash_arquivo"]) == 64


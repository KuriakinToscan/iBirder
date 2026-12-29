"""Testes do motor de varredura incremental de pastas (core/varredura_indice.py)."""
import os
import threading

from PIL import Image

from core.indice_fotos import IndiceFotos
from core.varredura_indice import varrer_pastas


def _xmp(tags):
    itens = "".join(f"<rdf:li>{t}</rdf:li>" for t in tags)
    return (
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description xmlns:lr="http://ns.adobe.com/lightroom/1.0/">'
        f"<lr:hierarchicalSubject><rdf:Bag>{itens}</rdf:Bag></lr:hierarchicalSubject>"
        "</rdf:Description></rdf:RDF></x:xmpmeta>"
    ).encode("utf-8")


def _salvar_foto(caminho, tags=None):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (32, 32), "olive")
    if tags is not None:
        img.save(caminho, xmp=_xmp(tags))
    else:
        img.save(caminho)
    return caminho


def test_varredura_recursiva_incremental_e_stamps(tmp_path):
    indice = IndiceFotos(tmp_path / "indice.db")
    raiz = tmp_path / "fotos"

    # Foto processada sem Stamps
    f1 = _salvar_foto(
        raiz / "f1.jpg",
        tags=[
            "iBirder|Taxonomia|ScientificName|Pitangus sulphuratus",
            "iBirder|Taxonomia|CommonName|Bem-te-vi",
            "iBirder|Registro|Data|2026-10-16 10:00",
        ],
    )
    # Foto processada em subpasta COM iBirder Stamps
    _salvar_foto(
        raiz / "sub" / "f2.jpg",
        tags=[
            "iBirder|Taxonomia|ScientificName|Turdus rufiventris",
            "iBirder|Taxonomia|CommonName|Sabiá-laranjeira",
            "iBirder|Publicacao|iBirderStamps|ST-500",
        ],
    )
    # Foto NÃO processada
    _salvar_foto(raiz / "crua.jpg")
    # Pasta oculta deve ser ignorada
    _salvar_foto(
        raiz / ".oculta" / "ignorada.jpg",
        tags=["iBirder|Taxonomia|ScientificName|Furnarius rufus"],
    )

    r1 = varrer_pastas(indice, [raiz], incluir_subpastas=True)
    assert r1.pastas_varridas == 1
    assert r1.arquivos_avaliados == 3
    assert r1.processadas_encontradas == 2
    assert r1.novas_ou_atualizadas == 2
    assert r1.nao_processadas == 1
    assert r1.sem_alteracao == 0

    stats = indice.estatisticas()
    assert stats["total"] == 2
    assert stats["stamps_publicadas"] == 1
    assert stats["stamps_pendentes"] == 1

    # Segunda varredura sem mudanças pula releitura (incremental)
    r2 = varrer_pastas(indice, [raiz], incluir_subpastas=True)
    assert r2.novas_ou_atualizadas == 0
    assert r2.sem_alteracao == 2

    # Foto f1 recebe tag do iBirder Stamps fora do app -> mtime/tamanho mudam e varredura atualiza
    _salvar_foto(
        f1,
        tags=[
            "iBirder|Taxonomia|ScientificName|Pitangus sulphuratus",
            "iBirder|Taxonomia|CommonName|Bem-te-vi",
            "iBirder|Publicacao|iBirderStamps|ST-501",
        ],
    )
    r3 = varrer_pastas(indice, [raiz], incluir_subpastas=True)
    assert r3.novas_ou_atualizadas == 1
    assert r3.sem_alteracao == 1
    assert indice.estatisticas()["stamps_publicadas"] == 2

    # Apagar f1 marca como arquivo ausente na próxima varredura
    f1.unlink()
    r4 = varrer_pastas(indice, [raiz], incluir_subpastas=True)
    assert r4.marcadas_ausentes == 1
    assert indice.estatisticas()["ausentes"] == 1


def test_varredura_ignora_symlink_e_suporta_cancelamento(tmp_path):
    indice = IndiceFotos(tmp_path / "indice.db")
    raiz = tmp_path / "fotos"
    fora = tmp_path / "fora"
    _salvar_foto(raiz / "a.jpg", tags=["iBirder|Taxonomia|ScientificName|Pitangus sulphuratus"])
    _salvar_foto(fora / "b.jpg", tags=["iBirder|Taxonomia|ScientificName|Furnarius rufus"])
    try:
        os.symlink(fora, raiz / "link_fora")
    except OSError:
        pass

    r = varrer_pastas(indice, [raiz], incluir_subpastas=True)
    assert r.processadas_encontradas == 1

    # Cancelamento imediato
    cancelar = threading.Event()
    cancelar.set()
    rc = varrer_pastas(indice, [raiz], cancelar=cancelar)
    assert rc.cancelada is True
    assert rc.arquivos_avaliados == 0


def test_varredura_pasta_inexistente(tmp_path):
    indice = IndiceFotos(tmp_path / "indice.db")
    r = varrer_pastas(indice, [tmp_path / "nao_existe"])
    assert r.pastas_varridas == 0
    assert len(r.pastas_inacessiveis) == 1


def test_foto_movida_com_uid_e_editada_atualiza_mesmo_registro(tmp_path):
    indice = IndiceFotos(tmp_path / "indice.db")
    pasta_a = tmp_path / "pasta_a"
    pasta_b = tmp_path / "pasta_b"
    uid = "11111111-2222-4333-8444-555555555555"

    original = _salvar_foto(
        pasta_a / "BemTeVi.jpg",
        tags=[
            "iBirder|Taxonomia|ScientificName|Pitangus sulphuratus",
            "iBirder|Taxonomia|CommonName|Bem-te-vi",
            f"iBirder|Arquivo|Id|{uid}",
        ],
    )
    r1 = varrer_pastas(indice, [pasta_a])
    assert r1.novas_ou_atualizadas == 1
    id_inicial = indice.obter_por_caminho(original)["id"]

    # Move para pasta_b, renomeia e recebe tag do iBirder Stamps (conteúdo/hash mudam, mas UUID permanece!)
    original.unlink()
    movida = _salvar_foto(
        pasta_b / "BemTeVi_Publicado.jpg",
        tags=[
            "iBirder|Taxonomia|ScientificName|Pitangus sulphuratus",
            "iBirder|Taxonomia|CommonName|Bem-te-vi",
            f"iBirder|Arquivo|Id|{uid}",
            "iBirder|Publicacao|iBirderStamps|ST-888",
        ],
    )

    r2 = varrer_pastas(indice, [pasta_a, pasta_b])
    assert r2.movidas_atualizadas == 1
    assert r2.marcadas_ausentes == 0
    assert indice.estatisticas()["total"] == 1
    reg_novo = indice.obter_por_caminho(movida)
    assert reg_novo is not None
    assert reg_novo["id"] == id_inicial
    assert reg_novo["arquivo_ausente"] is False
    assert reg_novo["publicado_stamps"] is True
    assert reg_novo["stamps_id"] == "ST-888"


def test_foto_antiga_sem_uid_movida_e_relocalizada_por_sha256_e_copia_nao_sobrescreve(tmp_path):
    import shutil

    indice = IndiceFotos(tmp_path / "indice.db")
    pasta_a = tmp_path / "a"
    pasta_b = tmp_path / "b"
    pasta_c = tmp_path / "c"
    pasta_b.mkdir()
    pasta_c.mkdir()

    # Foto antiga (v1.5, sem tag iBirder|Arquivo|Id)
    f_orig = _salvar_foto(
        pasta_a / "Sabia.jpg",
        tags=["iBirder|Taxonomia|ScientificName|Turdus rufiventris", "iBirder|Taxonomia|CommonName|Sabiá-laranjeira"],
    )
    varrer_pastas(indice, [pasta_a])
    id_orig = indice.obter_por_caminho(f_orig)["id"]

    # 1) Movida para pasta_b (original deixa de existir) -> atualiza mesmo id por SHA-256
    f_movida = pasta_b / "Sabia_Renomeado.jpg"
    shutil.move(str(f_orig), str(f_movida))
    r_mov = varrer_pastas(indice, [pasta_b])
    assert r_mov.movidas_atualizadas == 1
    assert indice.estatisticas()["total"] == 1
    assert indice.obter_por_caminho(f_movida)["id"] == id_orig

    # 2) Copiada para pasta_c (f_movida CONTINUA existindo) -> cria novo registro, não sobrescreve
    f_copia = pasta_c / "Sabia_Copia.jpg"
    shutil.copy2(str(f_movida), str(f_copia))
    r_cop = varrer_pastas(indice, [pasta_c])
    assert r_cop.novas_ou_atualizadas == 1
    assert r_cop.movidas_atualizadas == 0
    assert indice.estatisticas()["total"] == 2

    # 3) Deletar a cópia -> verificar_arquivos_existentes marca como ausente
    f_copia.unlink()
    ver = indice.verificar_arquivos_existentes()
    assert ver == {"ausentes_novos": 1, "reativados": 0, "total_ausentes": 1}
    assert indice.estatisticas()["ausentes"] == 1

    # 4) Restaurar a cópia -> verificar_arquivos_existentes reativa
    shutil.copy2(str(f_movida), str(f_copia))
    ver2 = indice.verificar_arquivos_existentes()
    assert ver2 == {"ausentes_novos": 0, "reativados": 1, "total_ausentes": 0}


"""Memória das fotos conferidas (core/memoria_ia.py) e o bônus no ranking do BioCLIP."""
import numpy as np
import pytest

from core import memoria_ia
from core.memoria_ia import MemoriaIA
from modules.step1_identity import bioclip


def _vetor(*valores):
    v = np.array(valores, dtype=np.float32)
    return v / np.linalg.norm(v)


def _classificador():
    c = bioclip.ClassificadorBioclip.__new__(bioclip.ClassificadorBioclip)
    c.especies = ["A a", "B b", "C c"]
    c.brasil = np.array([True, True, False])
    c.indices_brasil = np.flatnonzero(c.brasil)
    c.textos = np.eye(3, 4, dtype=np.float32)
    c.escala = 100.0
    return c


def test_bonus_maior_para_a_especie_da_foto_mais_parecida(tmp_path):
    m = MemoriaIA(tmp_path / "m.npz", "modelo-1")
    m.adicionar("f1.jpg", "A a", _vetor(1, 0, 0, 0))
    m.adicionar("f2.jpg", "B b", _vetor(0, 1, 0, 0))
    bonus = m.bonus(_vetor(0.9, 0.1, 0, 0), alfa=10, beta=10)
    assert bonus["A a"] > bonus["B b"] > 0
    assert bonus["A a"] <= 10.0


def test_bonus_usa_o_maximo_e_nao_a_soma(tmp_path):
    m = MemoriaIA(tmp_path / "m.npz", "modelo-1")
    for i in range(5):
        m.adicionar(f"b{i}.jpg", "B b", _vetor(0, 1, 0, 0))
    m.adicionar("a.jpg", "A a", _vetor(0, 1, 0, 0))
    bonus = m.bonus(_vetor(0, 1, 0, 0), alfa=10, beta=10)
    assert bonus["A a"] == pytest.approx(bonus["B b"])


def test_persistencia_e_modelo_diferente_comeca_vazia(tmp_path):
    caminho = tmp_path / "m.npz"
    m = MemoriaIA(caminho, "modelo-1")
    m.adicionar("f1.jpg", "A a", _vetor(1, 0, 0, 0))
    assert len(MemoriaIA(caminho, "modelo-1")) == 1
    nova = MemoriaIA(caminho, "modelo-2")
    assert len(nova) == 0
    assert (tmp_path / "m.modelo-modelo-1.npz").is_file()


def test_arquivo_corrompido_vira_copia_e_memoria_vazia(tmp_path):
    caminho = tmp_path / "m.npz"
    caminho.write_bytes(b"lixo")
    assert len(MemoriaIA(caminho, "modelo-1")) == 0
    assert (tmp_path / "m.corrompida.npz").is_file()


def test_mesma_foto_gravada_de_novo_troca_a_especie(tmp_path):
    m = MemoriaIA(tmp_path / "m.npz", "modelo-1")
    m.adicionar(tmp_path / "f.jpg", "A a", _vetor(1, 0, 0, 0))
    m.adicionar(tmp_path / "f.jpg", "B b", _vetor(1, 0, 0, 0))
    assert m.contagem() == {"B b": 1}


def test_teto_por_especie_descarta_a_mais_antiga(tmp_path, monkeypatch):
    monkeypatch.setattr(memoria_ia, "MAXIMO_POR_ESPECIE", 3)
    m = MemoriaIA(tmp_path / "m.npz", "modelo-1")
    for i in range(5):
        m.adicionar(f"f{i}.jpg", "A a", _vetor(1, i, 0, 0), salvar=False)
    assert m.contagem() == {"A a": 3}
    assert m._fotos[0].endswith("f2.jpg")


def test_remover_especie_e_zerar(tmp_path):
    caminho = tmp_path / "m.npz"
    m = MemoriaIA(caminho, "modelo-1")
    m.adicionar("a.jpg", "A a", _vetor(1, 0, 0, 0))
    m.adicionar("b.jpg", "B b", _vetor(0, 1, 0, 0))
    assert m.remover_especie("A a") == 1 and m.contagem() == {"B b": 1}
    m.zerar()
    assert len(m) == 0 and not caminho.exists()
    assert m.bonus(_vetor(1, 0, 0, 0)) == {}


def test_embedding_invalido_recusado(tmp_path):
    m = MemoriaIA(tmp_path / "m.npz", "modelo-1")
    with pytest.raises(ValueError):
        m.adicionar("a.jpg", "A a", np.zeros(4))
    m.adicionar("a.jpg", "A a", _vetor(1, 0, 0, 0))
    with pytest.raises(ValueError):
        m.adicionar("b.jpg", "B b", _vetor(1, 0, 0))


def test_ranking_com_bonus_troca_o_primeiro_e_soma_um():
    c = _classificador()
    emb = _vetor(0.6, 0.5, 0, 0)
    assert c.ranking(emb)[0][0] == "A a"
    com = c.ranking(emb, bonus={"B b": 20.0})
    assert com[0][0] == "B b" and sum(p for _, p in com) == pytest.approx(1.0)


def test_ranking_inclui_especie_confirmada_fora_do_brasil():
    c = _classificador()
    emb = _vetor(0, 0, 1, 0)
    assert "C c" not in [n for n, _ in c.ranking(emb)]
    com = c.ranking(emb, bonus={"C c": 1.0, "Inexistente x": 5.0})
    assert com[0][0] == "C c" and len(com) == 3


def test_registrar_gravacao_so_especie_e_com_memoria_ligada(tmp_path, monkeypatch):
    m = MemoriaIA(tmp_path / "m.npz", "modelo-1")
    monkeypatch.setattr(memoria_ia, "memoria_padrao", lambda: m)
    foto, renomeada = tmp_path / "IMG_1.jpg", tmp_path / "Pitangus sulphuratus.jpg"
    memoria_ia.lembrar_embedding(foto, _vetor(1, 0, 0, 0))
    ligada = {"ia_memoria": True}
    assert not memoria_ia.registrar_gravacao(foto, renomeada, {"nome_cientifico": "Pitangus sulphuratus"},
                                             {"ia_memoria": False})
    assert memoria_ia.registrar_gravacao(foto, renomeada, {"nome_cientifico": "Pitangus sulphuratus",
                                                           "rank": "especie"}, ligada)
    assert m.contagem() == {"Pitangus sulphuratus": 1}
    # Gravada de novo só com o gênero: sai da memória
    assert not memoria_ia.registrar_gravacao(renomeada, renomeada,
                                             {"nome_cientifico": "Pitangus", "rank": "genero"}, ligada)
    assert len(m) == 0
    # Sem embedding (não passou pela IA local): nada guardado
    assert not memoria_ia.registrar_gravacao(tmp_path / "outra.jpg", tmp_path / "outra.jpg",
                                             {"nome_cientifico": "Turdus rufiventris"}, ligada)


def test_parametros_do_config_com_valores_invalidos():
    assert memoria_ia.parametros_do_config({}) == (True, memoria_ia.ALFA_PADRAO, memoria_ia.BETA_PADRAO)
    assert memoria_ia.parametros_do_config({"ia_memoria_alfa": "x"})[1] == memoria_ia.ALFA_PADRAO
    assert memoria_ia.parametros_do_config({"ia_memoria_beta": 0})[2] == memoria_ia.BETA_PADRAO
    assert memoria_ia.parametros_do_config({"ia_memoria": False, "ia_memoria_alfa": 3})[:2] == (False, 3.0)


def test_simulacao_da_avaliacao_ganha_com_especie_ja_vista():
    from tools.avaliar_memoria import Foto, simular
    c = _classificador()
    # Fotos de "B b" que o texto confunde com "A a": a partir da segunda, a memória corrige
    fotos = [Foto(f"b{i}.jpg", f"/x/b{i}.jpg", "B b", float(i), _vetor(0.6, 0.5, 0, 0.01 * i)) for i in range(4)]
    sem = simular(fotos, c, 0.0, 10.0, so_brasil=True)
    com = simular(fotos, c, 20.0, 10.0, so_brasil=True)
    assert sum(sem.total()) == 0
    assert com.acertos["primeira"] == [False] and com.acertos["vista"] == [True, True, True]

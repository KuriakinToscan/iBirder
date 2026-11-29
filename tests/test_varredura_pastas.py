"""Varredura de pastas: subpastas com fotos ainda não processadas (core/varredura_pastas.py e o diálogo)."""
import os
import sys

import pytest
from PIL import Image

from core import varredura_pastas as vp


def _xmp(tags):
    itens = "".join(f"<rdf:li>{t}</rdf:li>" for t in tags)
    return (f'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
            f'<rdf:Description xmlns:lr="http://ns.adobe.com/lightroom/1.0/"><lr:hierarchicalSubject><rdf:Bag>'
            f'{itens}</rdf:Bag></lr:hierarchicalSubject></rdf:Description></rdf:RDF></x:xmpmeta>').encode("utf-8")


def _foto(caminho, processada=False):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (16, 16), "green")
    if processada:
        img.save(caminho, xmp=_xmp(["iBirder|Taxonomia|ScientificName|Pitangus sulphuratus"]))
    else:
        img.save(caminho)
    return caminho


@pytest.fixture
def acervo(tmp_path):
    """
    acervo/            a.png (nova)
      Viagem 10/       x.jpg (processada), y.JPEG (nova), nota.txt
      Viagem 2/        p.jpg (processada)
        Dia 1/         q.jpg (nova), r.jpg (nova)
      vazia/
      .oculta/         s.jpg (nova; não conta)
      $RECYCLE.BIN/    t.jpg (nova; não conta)
    """
    raiz = tmp_path / "acervo"
    _foto(raiz / "a.png")
    _foto(raiz / "Viagem 10" / "x.jpg", processada=True)
    _foto(raiz / "Viagem 10" / "y.JPEG")
    (raiz / "Viagem 10" / "nota.txt").write_text("não é foto")
    _foto(raiz / "Viagem 2" / "p.jpg", processada=True)
    _foto(raiz / "Viagem 2" / "Dia 1" / "q.jpg")
    _foto(raiz / "Viagem 2" / "Dia 1" / "r.jpg")
    (raiz / "vazia").mkdir()
    _foto(raiz / ".oculta" / "s.jpg")
    _foto(raiz / "$RECYCLE.BIN" / "t.jpg")
    return raiz


def test_conta_novas_por_pasta_com_o_registro_real(acervo):
    resultado = vp.varrer(acervo)
    por_pasta = {p.relativo: (p.novas, p.processadas, p.total) for p in resultado.pastas}
    assert por_pasta == {
        ".": (1, 0, 1),
        "Viagem 2": (0, 1, 1),
        os.path.join("Viagem 2", "Dia 1"): (2, 0, 2),
        "Viagem 10": (1, 1, 2),
    }
    # Ordem natural, pasta antes das filhas: Viagem 2 (e o Dia 1) antes de Viagem 10
    assert [p.relativo for p in resultado.pastas] == [".", "Viagem 2", os.path.join("Viagem 2", "Dia 1"), "Viagem 10"]
    assert resultado.total_fotos == 6 and resultado.total_novas == 4
    assert [p.relativo for p in resultado.pastas_com_novas] == [".", os.path.join("Viagem 2", "Dia 1"), "Viagem 10"]
    assert resultado.pastas_visitadas == 5  # raiz, Viagem 2, Dia 1, Viagem 10, vazia (ocultas e lixeira fora)
    assert not resultado.cancelada and not resultado.inacessiveis


def test_resumo_em_portugues(acervo):
    resultado = vp.varrer(acervo)
    assert vp.resumo(resultado) == "4 fotos novas em 3 pastas (de 6 fotos em 4 pastas)."
    vazia = vp.varrer(acervo / "vazia")
    assert vp.resumo(vazia) == "Nenhuma foto JPG ou PNG encontrada nesta pasta e nas subpastas."
    tudo = vp.varrer(acervo / "Viagem 2", ler_registro=lambda c: {"dados": {}})
    assert vp.resumo(tudo) == "Todas as 3 fotos já foram processadas pelo iBirder (2 pastas)."
    assert vp.formatar_numero(1234567) == "1.234.567"


def test_foto_ilegivel_conta_como_nova(tmp_path):
    (tmp_path / "corrompida.jpg").write_bytes(b"nao e jpeg")
    resultado = vp.varrer(tmp_path)
    assert [(p.novas, p.total) for p in resultado.pastas] == [(1, 1)]


def test_leitor_que_falha_nao_derruba_a_varredura(tmp_path):
    _foto(tmp_path / "a.jpg")

    def leitor(_caminho):
        raise RuntimeError("falhou")

    resultado = vp.varrer(tmp_path, ler_registro=leitor)
    assert resultado.total_novas == 1


def test_raiz_invalida(tmp_path):
    with pytest.raises(FileNotFoundError):
        vp.varrer(tmp_path / "nao_existe")
    arquivo = _foto(tmp_path / "a.jpg")
    with pytest.raises(NotADirectoryError):
        vp.varrer(arquivo)


def test_pasta_inacessivel_entra_na_lista_e_a_varredura_continua(acervo, monkeypatch):
    original = vp._ler_pasta

    def ler(pasta):
        if pasta.name == "Viagem 2":
            raise PermissionError(13, "Acesso negado")
        return original(pasta)

    monkeypatch.setattr(vp, "_ler_pasta", ler)
    resultado = vp.varrer(acervo)
    assert [(p.name, motivo) for p, motivo in resultado.inacessiveis] == [("Viagem 2", "Acesso negado")]
    assert [p.relativo for p in resultado.pastas] == [".", "Viagem 10"]  # o Dia 1 fica de fora junto
    assert vp.resumo(resultado).endswith("1 pasta não pôde ser lida.")


def test_cancelar_devolve_parcial_sem_pasta_pela_metade(acervo):
    lidas = []

    def leitor(caminho):
        lidas.append(caminho)
        return None

    resultado = vp.varrer(acervo, ler_registro=leitor, cancelado=lambda: len(lidas) >= 2)
    assert resultado.cancelada
    # a.png (raiz) completa; Viagem 2 teve p.jpg lida e o cancelamento veio antes de terminar o Dia 1
    assert [p.relativo for p in resultado.pastas] == [".", "Viagem 2"]
    assert vp.resumo(resultado).startswith("Busca interrompida. Parcial:")


def test_callbacks_de_progresso_e_de_pasta(acervo):
    progresso, encontradas = [], []
    vp.varrer(acervo, ao_progresso=lambda pastas, fotos, atual: progresso.append((pastas, fotos)),
              ao_encontrar=encontradas.append, intervalo_progresso=0)
    assert [p.relativo for p in encontradas][0] == "."
    assert len(encontradas) == 4
    assert progresso[-1] == (5, 6)


@pytest.mark.skipif(sys.platform == "win32", reason="link simbólico de pasta exige privilégio no Windows")
def test_nao_segue_link_de_pasta(tmp_path):
    raiz = tmp_path / "raiz"
    _foto(raiz / "a.jpg")
    os.symlink(raiz, raiz / "volta", target_is_directory=True)  # ciclo
    resultado = vp.varrer(raiz)
    assert [p.relativo for p in resultado.pastas] == ["."]


def test_dialogo_lista_pastas_com_novas_e_abre_na_fila(acervo, tmp_path, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication

    from ui.dialogs import varredura_dialog as vd

    QApplication.instance() or QApplication([])
    ini = str(tmp_path / "configuracoes.ini")
    monkeypatch.setattr(vd, "QSettings", lambda *_: QSettings(ini, QSettings.IniFormat))

    dialogo = vd.DialogoVarredura(permite_fila=True, pasta_inicial=str(acervo))
    assert dialogo._thread is not None
    dialogo._thread.wait(10000)
    QApplication.processEvents()

    assert dialogo.resultado is not None and not dialogo.resultado.cancelada
    assert dialogo.lbl_status.text() == "4 fotos novas em 3 pastas (de 6 fotos em 4 pastas)."
    linhas = dialogo.linhas_visiveis()
    assert {nome: (n, p, t) for nome, n, p, t in linhas} == {
        "acervo (a pasta escolhida)": (1, 0, 1),
        os.path.join("Viagem 2", "Dia 1"): (2, 0, 2),
        "Viagem 10": (1, 1, 2),
    }

    # Ordenar por "Fotos novas" (decrescente) põe o Dia 1 em cima
    dialogo.arvore.sortByColumn(vd.COL_NOVAS, vd.Qt.DescendingOrder)
    assert dialogo.linhas_visiveis()[0][0] == os.path.join("Viagem 2", "Dia 1")

    # Mostrar também as sem novas inclui "Viagem 2"
    dialogo.chk_todas.setChecked(True)
    assert len(dialogo.linhas_visiveis()) == 4

    assert not dialogo.btn_fila.isEnabled()  # nada selecionado
    dialogo.arvore.setCurrentItem(dialogo.arvore.topLevelItem(0))
    assert dialogo.btn_fila.isEnabled()
    escolhida = dialogo.pasta_selecionada()
    dialogo.abrir_na_fila()
    assert dialogo.result() == vd.BaseDialog.Accepted
    assert dialogo.pasta_para_fila == escolhida


def test_dialogo_sem_fila_esconde_o_botao_e_para_ao_fechar(acervo, tmp_path, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication

    from ui.dialogs import varredura_dialog as vd

    QApplication.instance() or QApplication([])
    ini = str(tmp_path / "configuracoes.ini")
    monkeypatch.setattr(vd, "QSettings", lambda *_: QSettings(ini, QSettings.IniFormat))

    # Leitor lento: a varredura ainda está andando quando o diálogo fecha
    import threading
    liberar = threading.Event()

    def leitor_lento(_caminho):
        liberar.wait(0.2)
        return None

    monkeypatch.setattr(vp, "_leitor_padrao", lambda: leitor_lento)
    dialogo = vd.DialogoVarredura(permite_fila=False, pasta_inicial=str(acervo))
    assert dialogo.btn_fila.isHidden()
    assert dialogo.em_andamento()
    dialogo.reject()  # fecha no meio: para e espera a thread
    assert dialogo._thread is None
    assert dialogo.pasta_para_fila is None

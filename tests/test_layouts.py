"""
Layouts da janela principal (v1.4): cada layout usa todos os painéis uma única vez e
trocar de layout só reparenta os painéis (o conteúdo não é recriado). Sem QtWebEngine:
os painéis aqui são widgets simples.
"""
import os
from dataclasses import fields

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QEvent  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel  # noqa: E402

from ui.layouts import (LAYOUT_PADRAO, LAYOUTS, PAINEIS_EXTRAS,  # noqa: E402
                        Paineis, obter_layout)


def _paineis():
    QApplication.instance() or QApplication([])
    return Paineis(**{f.name: QLabel(f.name) for f in fields(Paineis)})


def _contem(raiz, widget):
    pai = widget.parentWidget()
    while pai is not None:
        if pai is raiz:
            return True
        pai = pai.parentWidget()
    return False


def test_registro():
    assert LAYOUT_PADRAO in LAYOUTS
    assert obter_layout(None).id == LAYOUT_PADRAO
    assert obter_layout("inexistente").id == LAYOUT_PADRAO
    for id_layout, layout in LAYOUTS.items():
        assert layout.id == id_layout and layout.nome and layout.descricao
    # Ids legados (v1.4/v1.6) levam aos 3 novos layouts da v2.0
    assert obter_layout("guiado").id == "trilha_fluida"
    assert obter_layout("trilha").id == "trilha_fluida"
    assert obter_layout("cartoes").id == "estudio"
    assert obter_layout("foco").id == "estudio"
    assert obter_layout("completo").id == "estudio"
    assert obter_layout("compacto").id == "estudio"
    assert obter_layout("mesa").id == "mesa_luz_unificada"
    assert obter_layout("quadro").id == "mesa_luz_unificada"
    assert obter_layout("mesa_luz").id == "mesa_luz_unificada"
    assert set(LAYOUTS) == {"estudio", "trilha_fluida", "mesa_luz_unificada"}
    assert LAYOUT_PADRAO == "estudio"


@pytest.mark.parametrize("layout", LAYOUTS.values(), ids=list(LAYOUTS))
def test_layout_usa_todos_os_paineis(layout):
    paineis = _paineis()
    central = layout.montar(paineis)
    assert set(layout.paineis_extras) <= set(PAINEIS_EXTRAS)
    esperados = [f.name for f in fields(Paineis)
                 if f.name not in PAINEIS_EXTRAS or f.name in layout.paineis_extras]
    faltando = [nome for nome in esperados if not _contem(central, getattr(paineis, nome))]
    assert not faltando, f"{layout.id} não posicionou: {faltando}"
    sobrando = [nome for nome in PAINEIS_EXTRAS
                if nome not in layout.paineis_extras and _contem(central, getattr(paineis, nome))]
    assert not sobrando, f"{layout.id} posicionou painel que não declarou: {sobrando}"


@pytest.mark.parametrize("layout", LAYOUTS.values(), ids=list(LAYOUTS))
def test_trocar_layout_reaproveita_paineis(layout):
    paineis = _paineis()
    paineis.identificacao.setText("Turdus rufiventris")
    primeiro = layout.montar(paineis)
    segundo = obter_layout(LAYOUT_PADRAO).montar(paineis)
    padrao = obter_layout(LAYOUT_PADRAO)
    for f in fields(Paineis):
        if f.name in PAINEIS_EXTRAS and f.name not in padrao.paineis_extras:
            continue
        painel = getattr(paineis, f.name)
        assert _contem(segundo, painel) and not _contem(primeiro, painel)
    primeiro.deleteLater()  # descartar o antigo não leva os painéis junto
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert paineis.identificacao.text() == "Turdus rufiventris"


def test_trilha_fluida_segue_a_etapa_e_volta_sem_perder_dados():
    from ui import estado_identificacao as ei
    from ui.layouts import trilha_fluida as tf

    paineis = _paineis()
    estado = ei.EstadoIdentificacao()
    central = tf.LayoutTrilhaFluida().montar(paineis, estado)
    central.resize(1280, 720)
    central.show()
    controle = central.controle_trilha

    # Sem foto: abre no passo 1 (Foto)
    assert controle._atual == tf.PASSO_FOTO
    assert paineis.foto.isVisibleTo(central) and paineis.fila.isVisibleTo(central)

    # Resultado: avança para Conferir
    estado.foto_aberta("C:/fotos/IMG_4520.JPG")
    estado.identificacao_concluida({"nome_cientifico": "Turdus rufiventris", "status_msg": "ok"})
    assert controle._atual == tf.PASSO_CONFERIR
    assert "Turdus rufiventris" in controle._lbl_status.text()

    # Avançar até Conhecer e Gravar
    controle.avancar()
    assert controle._atual == tf.PASSO_CONHECER and paineis.descricao.isVisibleTo(central)
    controle.avancar()
    assert controle._atual == tf.PASSO_GRAVAR and paineis.btn_gravar.isVisibleTo(central)
    # Botão iNaturalist fica suprimido temporariamente na v2.0
    assert not paineis.btn_publicar.isVisibleTo(central)

    # Voltar preserva espécie
    controle.voltar()
    assert controle._atual == tf.PASSO_CONHECER and estado.nome_cientifico == "Turdus rufiventris"
    central.close()


def test_trilha_fluida_gravada_vai_para_etapa_gravar():
    from ui import estado_identificacao as ei
    from ui.layouts import trilha_fluida as tf

    paineis = _paineis()
    estado = ei.EstadoIdentificacao()
    central = tf.LayoutTrilhaFluida().montar(paineis, estado)
    controle = central.controle_trilha
    estado.foto_aberta("ave.jpg")
    estado.identificacao_concluida({"nome_cientifico": "Cyanocorax caeruleus", "status_msg": "ok"})
    estado.gravada()
    assert controle._atual == tf.PASSO_GRAVAR


def test_config_antiga_sem_layout_cai_no_estudio(tmp_path, monkeypatch):
    import json

    from core import config as cfg

    caminho = tmp_path / "config.json"
    monkeypatch.setattr(cfg, "obter_caminho_config", lambda: caminho)
    assert cfg.carregar_config()["layout"] == "estudio"  # instalação nova v2.0
    assert cfg.carregar_config()["modo"] == "escuro"
    assert cfg.carregar_config()["tema"] == "clean"
    caminho.write_text(json.dumps({"tema": "clean"}), encoding="utf-8")
    assert cfg.carregar_config()["layout"] == "estudio"
    caminho.write_text(json.dumps({"layout": "foco"}), encoding="utf-8")
    assert cfg.carregar_config()["layout"] == "estudio"
    caminho.write_text(json.dumps({"layout": "quadro"}), encoding="utf-8")
    assert cfg.carregar_config()["layout"] == "mesa_luz_unificada"
    caminho.write_text(json.dumps({"layout": "mesa"}), encoding="utf-8")
    assert cfg.carregar_config()["layout"] == "mesa_luz_unificada"
    caminho.write_text(json.dumps({"layout": "guiado"}), encoding="utf-8")
    assert cfg.carregar_config()["layout"] == "trilha_fluida"

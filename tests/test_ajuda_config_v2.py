"""Testes das telas de Ajuda e Configurações v2.0."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import patch

import pytest

RAIZ = Path(__file__).resolve().parent.parent


def test_miniaturas_layouts_v2_existem():
    pasta = RAIZ / "assets" / "layouts"
    for nome in ("estudio.png", "trilha_fluida.png", "mesa_luz_unificada.png"):
        assert (pasta / nome).exists(), f"Miniatura ausente: {nome}"
        assert (pasta / nome).stat().st_size > 0


def test_manual_usuario_v2_secoes_busca_e_callbacks():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication

    from ui.dialogs.manual_dialog import ManualUsuarioDialog

    QApplication.instance() or QApplication([])
    chamados = []
    dlg = ManualUsuarioDialog(
        secao_inicial="nuvem",
        on_verificar_atualizacoes=lambda: chamados.append("atualizacoes"),
        on_copiar_diagnostico=lambda: chamados.append("diagnostico"),
        on_abrir_logs=lambda: chamados.append("logs"),
    )
    try:
        assert len(dlg._botoes_secao) == 8
        assert dlg._secao_ativa == "nuvem"
        html_creditos = dlg.lbl_creditos.text()
        assert "Repositório" in html_creditos
        assert "Kuriakin H. Toscan - 2026" in html_creditos
        assert "Licença GNU GPL v3" in html_creditos

        # Conteúdo revisado
        dlg.abrir_secao("gravar")
        texto_gravar = dlg.browser.toPlainText()
        assert "exif da imagem" in texto_gravar
        assert "iBirder > Arquivo > Id" in texto_gravar

        dlg.abrir_secao("stamps")
        assert "álbum de fotos online" in dlg.browser.toPlainText()

        dlg.abrir_secao("ficha")
        assert "localiza o bioma conforme mapa do IBGE (offline)" in dlg.browser.toPlainText()

        # Busca instantânea
        dlg.input_busca.setText("Portaria MMA")
        assert not dlg.barra_busca.isHidden()
        assert "1 seção encontrada" in dlg.lbl_resultado_busca.text() or "seções encontradas" in dlg.lbl_resultado_busca.text()

        # Callbacks de suporte
        dlg.btn_atualizacoes.click()
        dlg.btn_diagnostico.click()
        dlg.btn_logs.click()
        assert chamados == ["atualizacoes", "diagnostico", "logs"]

        # Sem termos antigos
        guia = (RAIZ / "guia_do_usuario.md").read_text(encoding="utf-8")
        assert "figurinhas" not in guia.lower()
        assert "sem abrir janelas visíveis" not in guia.lower()
    finally:
        dlg.close()


def test_configuracoes_v2_sem_paletas_e_rollback_no_reject():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication

    from core.style_manager import StyleManager
    from ui.dialogs.api_settings_dialog import APISettingsDialog

    app = QApplication.instance() or QApplication([])
    StyleManager.apply_theme(app, tema="clean", modo="escuro")

    cfg = {"tema": "clean", "modo": "escuro", "layout": "estudio"}
    with patch("ui.dialogs.api_settings_dialog.carregar_config", return_value=dict(cfg)):
        dlg = APISettingsDialog()
        try:
            assert dlg.abas.count() == 4
            assert not hasattr(dlg, "botoes_tema")
            assert set(dlg.botoes_layout.keys()) == {"estudio", "trilha_fluida", "mesa_luz_unificada"}
            assert dlg.botoes_modo["escuro"].isChecked()

            # Prévia para claro e cancelamento deve reverter para escuro
            dlg.botoes_modo["claro"].setChecked(True)
            assert not StyleManager.modo_escuro()

            # Teste inline sem chave mostra banner de aviso
            dlg.abas.setCurrentIndex(2)
            dlg.input_inat.setText("")
            dlg.input_google.setText("")
            dlg.test_keys()
            assert not dlg.banner_chaves.isHidden()
            assert dlg.banner_chaves.property("estado") == "aviso"

            dlg.reject()
            assert StyleManager.modo_escuro()
        finally:
            dlg.close()

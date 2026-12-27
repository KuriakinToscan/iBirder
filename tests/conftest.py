import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _qsettings_temporario(tmp_path, monkeypatch):
    """
    O painel da fila guarda a última pasta e as opções no QSettings: nos testes,
    num arquivo temporário, para não mexer nas configurações de quem roda os testes.
    """
    try:
        from PySide6.QtCore import QSettings

        from ui.widgets import painel_fila
    except ImportError:
        return
    ini = str(tmp_path / "qsettings_teste.ini")
    monkeypatch.setattr(painel_fila, "QSettings", lambda *_: QSettings(ini, QSettings.IniFormat))


@pytest.fixture(autouse=True)
def _memoria_ia_temporaria(tmp_path, monkeypatch):
    """A memória da IA (core/memoria_ia.py) dos testes nunca é a do usuário."""
    from core import memoria_ia
    monkeypatch.setattr(memoria_ia, "_memoria", memoria_ia.MemoriaIA(tmp_path / "memoria_ia.npz", "teste"))


@pytest.fixture(autouse=True)
def _indice_fotos_temporario(tmp_path, monkeypatch):
    """O índice de fotos (core/indice_fotos.py) dos testes nunca toca no banco real do usuário."""
    from core import indice_fotos
    monkeypatch.setattr(indice_fotos, "_indice", indice_fotos.IndiceFotos(tmp_path / "indice_fotos.db"))


@pytest.fixture(autouse=True, scope="module")
def _coletar_lixo_por_modulo():
    """
    Coleta os widgets Qt órfãos ao fim de cada módulo, com o QApplication ainda vivo. Sem isso,
    o gc final do pytest (pytest_unconfigure) destrói ciclos de widgets numa ordem que às vezes
    termina em falha de segmentação depois de todos os testes passarem.
    """
    yield
    import gc
    gc.collect()

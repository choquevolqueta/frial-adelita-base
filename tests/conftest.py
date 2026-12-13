import pytest

from src import config


@pytest.fixture(autouse=True)
def base_de_datos_aislada(tmp_path, monkeypatch):
    """Cada test usa una base inexistente salvo que él mismo cree una."""
    monkeypatch.setattr(config, "DB_DATOS", tmp_path / "sin-base.db")

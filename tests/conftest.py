import pytest

import i18n


@pytest.fixture(autouse=True)
def interface_em_portugues(monkeypatch):
    """Os testes nao dependem do idioma do Windows nem do config.json de quem os roda."""
    monkeypatch.setattr(i18n, "_current", "pt")

import tkinter as tk
from tkinter import ttk

import pytest

import config
import i18n
import settings


def _widgets(pai):
    for filho in pai.winfo_children():
        yield filho
        yield from _widgets(filho)


@pytest.fixture
def abrir(tmp_path, monkeypatch):
    """Abre a janela de verdade, entrega os widgets a `acao` no lugar do mainloop e fecha."""
    try:
        tk.Tk().destroy()
    except tk.TclError:
        pytest.skip("sem tela para abrir o Tk")
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(settings, "_input_devices", lambda: [(1, "Mic A"), (7, "Mic B")])

    def _abrir(idioma, acao):
        def mainloop(root, _n=0):
            try:
                acao(root, list(_widgets(root)))
            finally:
                root.destroy()

        monkeypatch.setattr(tk.Tk, "mainloop", mainloop)
        i18n.set_language(idioma)
        settings.open_settings()

    return _abrir


def _salvar(widgets):
    texto = i18n.t("settings.save")
    next(w for w in widgets if isinstance(w, ttk.Button) and w.cget("text") == texto).invoke()


@pytest.mark.parametrize("idioma", i18n.STRINGS)
@pytest.mark.parametrize("mic", [None, 7])
def test_salvar_sem_mexer_preserva_o_config(abrir, idioma, mic):
    antes = config.DEFAULTS | {"mic_device": mic, "language": "auto", "ui_language": idioma}
    config.save(antes)
    abrir(idioma, lambda root, widgets: _salvar(widgets))
    assert config.load() == antes


def test_seletor_grava_o_idioma_da_interface_sem_mudar_o_do_ditado(abrir):
    def escolher_ingles(root, widgets):
        seletor = next(w for w in widgets if isinstance(w, ttk.Combobox)
                       and i18n.t("settings.ui_language_auto") in w.cget("values"))
        seletor.set("English")
        _salvar(widgets)

    abrir("pt", escolher_ingles)
    salvo = config.load()
    assert (salvo["ui_language"], salvo["language"]) == ("en", "pt")


def test_valor_invalido_aparece_como_igual_ao_windows(abrir):
    config.save(config.DEFAULTS | {"ui_language": ["xx"]})
    abrir("en", lambda root, widgets: _salvar(widgets))
    assert config.load()["ui_language"] == "auto"

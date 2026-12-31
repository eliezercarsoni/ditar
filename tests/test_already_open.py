import sys

import pytest

import ditar


def test_segundo_clique_avisa_e_nao_carrega_o_modelo(monkeypatch):
    avisos = []
    monkeypatch.setattr(sys, "argv", ["ditar"])
    monkeypatch.setattr(ditar.config, "load", lambda: {"mode": "hold", "hotkey": "ctrl+shift+f9"})
    monkeypatch.setattr(ditar.sistema, "acquire_single_instance", lambda: False)
    monkeypatch.setattr(ditar, "_show_already_open", lambda *a: avisos.append(a))
    monkeypatch.setattr(ditar, "load_model", lambda *a: pytest.fail("nao devia carregar o modelo"))
    ditar.main()
    assert avisos == [("hold", "ctrl+shift+f9")]


def test_aviso_mostra_o_atalho_configurado(monkeypatch):
    import ctypes

    caixas = []

    class User32:
        @staticmethod
        def MessageBoxW(_dono, texto, titulo, _tipo):
            caixas.append((titulo, texto))

    monkeypatch.setattr(ctypes, "windll", type("W", (), {"user32": User32}))
    ditar._show_already_open("toggle", "ctrl+alt+d")
    titulo, texto = caixas[0]
    assert titulo == "Ditar"
    assert "já está aberto" in texto
    assert "Aperte CTRL+ALT+D" in texto

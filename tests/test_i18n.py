import json
import re
import string
import sys
from pathlib import Path

import pytest

import config
import i18n

ROOT = Path(__file__).resolve().parent.parent


def _campos(texto):
    return {nome for _, nome, _, _ in string.Formatter().parse(texto) if nome is not None}


@pytest.fixture
def config_json(tmp_path, monkeypatch):
    """Grava um config.json falso e faz o proximo t() ler o idioma dele."""
    caminho = tmp_path / "config.json"
    monkeypatch.setattr(config, "CONFIG_PATH", caminho)
    monkeypatch.setattr(i18n, "_current", None)
    return lambda dados: caminho.write_text(json.dumps(dados), encoding="utf-8")


@pytest.mark.parametrize("idioma", i18n.STRINGS)
def test_idiomas_tem_as_mesmas_chaves_e_os_mesmos_campos(idioma):
    pt, outro = i18n.STRINGS["pt"], i18n.STRINGS[idioma]
    assert outro.keys() == pt.keys()
    assert {k: _campos(v) for k, v in outro.items()} == {k: _campos(v) for k, v in pt.items()}


def test_todo_idioma_tem_nome_no_seletor():
    assert i18n.LANGUAGE_NAMES.keys() == i18n.STRINGS.keys()


def test_chaves_usadas_no_codigo_existem():
    usadas = set()
    for arquivo in ROOT.glob("*.py"):
        if arquivo.name != "i18n.py":
            usadas |= set(re.findall(r'\bt\(\s*"([^"]+)"', arquivo.read_text(encoding="utf-8")))
    assert usadas
    assert usadas <= i18n.STRINGS["pt"].keys()


@pytest.mark.parametrize("atual, outro", [("pt", "en"), ("en", "pt")])
def test_chave_ausente_cai_para_o_outro_idioma(monkeypatch, atual, outro):
    monkeypatch.setitem(i18n.STRINGS[outro], "teste.so_no_outro", "achei {n}")
    i18n.set_language(atual)
    assert i18n.t("teste.so_no_outro", n=3) == "achei 3"


def test_chave_desconhecida_devolve_a_propria_chave():
    assert i18n.t("nao.existe") == "nao.existe"
    assert i18n.t("nao.existe", n=1) == "nao.existe"


@pytest.mark.parametrize(
    "do_windows, esperado",
    [("pt_BR", "pt"), ("pt_PT", "pt"), ("en_US", "en"), ("de_DE", "en"), (None, "en")],
)
def test_auto_segue_o_idioma_do_windows(monkeypatch, do_windows, esperado):
    monkeypatch.setattr(i18n, "_windows_locale", lambda: do_windows)
    assert i18n.resolve("auto") == esperado


def test_falha_ao_consultar_o_windows_mantem_portugues(monkeypatch):
    def falha():
        raise OSError

    monkeypatch.setattr(i18n, "_windows_locale", falha)
    assert i18n.resolve("auto") == "pt"


@pytest.mark.skipif(sys.platform != "win32", reason="API do Windows")
def test_consulta_real_ao_windows():
    assert re.match(r"[a-z]{2,3}_", i18n._windows_locale())


def test_escolha_do_config_vale_mais_que_o_windows(config_json, monkeypatch):
    monkeypatch.setattr(i18n, "_windows_locale", lambda: "pt_BR")
    config_json({"ui_language": "en"})
    assert i18n.t("settings.save") == "Save"


@pytest.mark.parametrize("valor", ["xx", "", None, 5, ["en"], {"a": 1}])
def test_valor_invalido_no_config_vale_auto(config_json, monkeypatch, valor):
    monkeypatch.setattr(i18n, "_windows_locale", lambda: "en_US")
    config_json({"ui_language": valor})
    assert i18n.t("settings.save") == "Save"

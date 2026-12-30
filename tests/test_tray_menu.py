from types import SimpleNamespace

import pystray
import pytest

import ditar

LER = "Ler texto copiado / parar leitura"


def _itens_visiveis(monkeypatch, leitor):
    menus = []

    def icone_falso(_nome, _imagem, _titulo, menu):
        menus.append(menu)
        return SimpleNamespace(run=lambda: None)

    monkeypatch.setattr(pystray, "Icon", icone_falso)
    app = SimpleNamespace(leitor=leitor, _tray_image=lambda: None, _tray_title=lambda: "")
    ditar.Ditador.run_tray(app)
    return [item.text for item in menus[0]]


@pytest.mark.parametrize("leitor, aparece", [(None, False), (object(), True)])
def test_item_de_leitura_so_aparece_com_o_falar(monkeypatch, leitor, aparece):
    itens = _itens_visiveis(monkeypatch, leitor)
    assert (LER in itens) is aparece
    assert {"Configuracoes...", "Sair"} <= set(itens)

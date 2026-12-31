"""Camada de plataforma: backend Windows com as chamadas do sistema simuladas, e falta de backend."""
import ctypes
import subprocess
import sys
from pathlib import Path

import pytest

import plataforma
from plataforma import windows

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture
def win():
    return plataforma.load("win32")


@pytest.fixture
def chamadas(monkeypatch):
    """Troca clipboard, teclado e sleep por versoes que so anotam a ordem das chamadas."""
    log = []
    monkeypatch.setattr(windows.pyperclip, "paste", lambda: log.append("paste") or "antigo")
    monkeypatch.setattr(windows.pyperclip, "copy", lambda t: log.append(("copy", t)))
    monkeypatch.setattr(windows.keyboard, "send", lambda t: log.append(("send", t)))
    monkeypatch.setattr(windows.time, "sleep", lambda s: log.append(("sleep", s)))
    return log


def _user32_falso(monkeypatch, aceita=lambda n: n):
    """SendInput de mentira; devolve a lista de (codigo UTF-16, flags) recebida."""
    eventos = []

    class User32:
        @staticmethod
        def SendInput(n, ponteiro, tamanho):
            assert tamanho == ctypes.sizeof(windows._INPUT)
            eventos.extend((e.u.ki.wScan, e.u.ki.dwFlags) for e in ponteiro._obj)
            return aceita(n)

    monkeypatch.setattr(ctypes, "WinDLL", lambda *_a, **_k: User32, raising=False)
    monkeypatch.setattr(ctypes, "get_last_error", lambda: 5, raising=False)
    monkeypatch.setattr(ctypes, "WinError", lambda c: OSError(f"erro {c}"), raising=False)
    return eventos


# -- injecao de texto --------------------------------------------------------
def test_cola_e_restaura_o_clipboard_na_ordem_e_nos_tempos_certos(win, chamadas):
    win.inject_text("ação")
    assert chamadas == ["paste", ("copy", "ação"), ("sleep", 0.05), ("send", "ctrl+v"),
                        ("sleep", 0.20), ("copy", "antigo")]


def test_texto_vazio_nao_mexe_no_clipboard(win, chamadas):
    win.inject_text("")
    assert chamadas == []


def test_clipboard_ilegivel_ainda_cola(win, chamadas, monkeypatch):
    def falha():
        raise RuntimeError("ocupado")

    monkeypatch.setattr(windows.pyperclip, "paste", falha)
    win.inject_text("oi")
    assert ("send", "ctrl+v") in chamadas
    assert chamadas[-1] == ("copy", "")


def test_falha_no_ctrl_v_restaura_o_clipboard_antes_de_digitar(win, chamadas, monkeypatch):
    def falha(_t):
        raise RuntimeError("sem teclado")

    monkeypatch.setattr(windows.keyboard, "send", falha)
    monkeypatch.setattr(windows, "_inject_sendinput", lambda t: chamadas.append(("digita", t)))
    win.inject_text("oi")
    assert chamadas[-2:] == [("copy", "antigo"), ("digita", "oi")]


def _clipboard_ocupado(_texto):
    raise RuntimeError("clipboard ocupado")


def test_clipboard_ocupado_digita_por_sendinput(win, chamadas, monkeypatch, capsys):
    monkeypatch.setattr(windows.pyperclip, "copy", _clipboard_ocupado)
    eventos = _user32_falso(monkeypatch)
    win.inject_text("ã😀")
    # o emoji vira dois codigos (par substituto); cada codigo desce e sobe
    assert eventos == [(c, f) for c in (0xE3, 0xD83D, 0xDE00) for f in (0x4, 0x6)]
    assert ("send", "ctrl+v") not in chamadas
    assert "caindo p/ SendInput" in capsys.readouterr().err


def test_clipboard_e_sendinput_falhando_so_avisa(win, chamadas, monkeypatch, capsys):
    monkeypatch.setattr(windows.pyperclip, "copy", _clipboard_ocupado)
    _user32_falso(monkeypatch, aceita=lambda n: 0)
    win.inject_text("oi")
    assert "falha ao injetar texto (clipboard e SendInput): erro 5" in capsys.readouterr().err


@pytest.mark.skipif(sys.platform != "win32", reason="os tipos do Win32 so tem o tamanho certo no Windows")
def test_tamanho_do_input_bate_com_o_do_win32():
    assert ctypes.sizeof(windows._INPUT) == 40


# -- atalho global -----------------------------------------------------------
@pytest.mark.parametrize("kw, ao_soltar", [({}, False), ({"on_release": True}, True)])
def test_registra_o_atalho(win, monkeypatch, kw, ao_soltar):
    registros = []
    monkeypatch.setattr(windows.keyboard, "add_hotkey", lambda *a, **k: registros.append((a, k)))
    win.add_hotkey("ctrl+alt+d", print, **kw)
    assert registros == [(("ctrl+alt+d", print), {"trigger_on_release": ao_soltar})]


def test_remover_atalhos_tolera_nenhum_registrado(win, monkeypatch):
    chamou = []

    def falha():
        chamou.append(True)
        raise AttributeError

    monkeypatch.setattr(windows.keyboard, "unhook_all_hotkeys", falha)
    win.remove_hotkeys()
    assert chamou == [True]


def test_tecla_apertada_e_espera_vao_para_o_keyboard(win, monkeypatch):
    esperas = []
    monkeypatch.setattr(windows.keyboard, "is_pressed", lambda k: k == "ctrl")
    monkeypatch.setattr(windows.keyboard, "wait", lambda: esperas.append(True))
    assert win.is_pressed("ctrl") and not win.is_pressed("d")
    win.wait()
    assert esperas == [True]


# -- app em foco e instancia unica -------------------------------------------
def test_titulo_da_janela_em_foco(win, monkeypatch):
    class User32:
        GetForegroundWindow = staticmethod(lambda: 7)
        GetWindowTextLengthW = staticmethod(lambda _h: len("Anotações"))

        @staticmethod
        def GetWindowTextW(hwnd, buf, tamanho):
            assert (hwnd, tamanho) == (7, len("Anotações") + 1)
            buf.value = "Anotações"

    monkeypatch.setattr(ctypes, "windll", type("W", (), {"user32": User32}), raising=False)
    assert win.foreground_app() == "Anotações"


def test_sem_janela_em_foco_devolve_vazio(win, monkeypatch):
    monkeypatch.setattr(ctypes, "windll", None, raising=False)
    assert win.foreground_app() == ""


@pytest.mark.parametrize("erro, unica", [(0, True), (183, False)])
def test_instancia_unica(win, monkeypatch, erro, unica):
    nomes = []

    class Kernel32:
        def __init__(self, *_a, **_k):
            def criar(_seguranca, _dono, nome):
                nomes.append(nome)
            self.CreateMutexW = criar

    monkeypatch.setattr(ctypes, "WinDLL", Kernel32, raising=False)
    monkeypatch.setattr(ctypes, "get_last_error", lambda: erro, raising=False)
    assert win.acquire_single_instance() is unica
    assert nomes == ["DitarVoiceDaemonSingleton"]  # mudar o nome deixaria duas versoes abertas juntas


def test_instancia_unica_na_duvida_deixa_rodar(win, monkeypatch):
    monkeypatch.setattr(ctypes, "WinDLL", None, raising=False)
    assert win.acquire_single_instance() is True


# -- sistema sem backend -----------------------------------------------------
RECURSOS = {
    "add_hotkey": ("ctrl+alt+d", print),
    "remove_hotkeys": (),
    "is_pressed": ("ctrl",),
    "wait": (),
    "inject_text": ("oi",),
    "foreground_app": (),
    "acquire_single_instance": (),
}


@pytest.mark.parametrize("sistema, issue", [("linux", 13), ("darwin", 14)])
@pytest.mark.parametrize("recurso", RECURSOS)
def test_sem_backend_o_erro_e_claro(sistema, issue, recurso):
    backend = plataforma.load(sistema)  # carregar nao falha; usar, sim
    with pytest.raises(plataforma.UnsupportedPlatform, match=rf"\({sistema}\).*issues/{issue}$"):
        getattr(backend, recurso)(*RECURSOS[recurso])


def test_windows_implementa_a_interface_inteira():
    publicos = {n for n in vars(plataforma.Platform) if not n.startswith("_")}
    assert publicos == set(RECURSOS)
    assert publicos <= set(vars(windows.WindowsPlatform))


def test_fora_do_windows_nao_importa_as_bibliotecas_do_windows():
    codigo = ("import sys; sys.platform = 'linux'; import plataforma; plataforma.load(); "
              "assert not {'keyboard', 'pyperclip', 'plataforma.windows'} & set(sys.modules)")
    subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, check=True)


def test_spec_do_executavel_lista_os_modulos_da_camada():
    spec = (RAIZ / "build" / "ditar.spec").read_text(encoding="utf-8")
    for arquivo in (RAIZ / "plataforma").glob("*.py"):
        modulo = "plataforma" if arquivo.stem == "__init__" else f"plataforma.{arquivo.stem}"
        assert f'"{modulo}"' in spec

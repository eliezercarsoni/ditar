"""O microfone pode levar segundos para ligar; o atalho nao pode esperar por ele."""
import threading
import time

import numpy as np
import pytest

import ditar


class MicFalso:
    """`_open_mic` de mentira: cada abertura so termina quando o teste liberar."""

    def __init__(self):
        self.liberar = threading.Event()
        self.aberturas = 0
        self.ligados = 0
        self.erro = None

    def __call__(self, _device, frames):
        self.aberturas += 1
        assert self.liberar.wait(5)
        if self.erro:
            raise self.erro
        frames.append(np.ones((1600, 1), dtype=np.float32))
        self.ligados += 1
        return self

    def stop(self):
        pass

    def close(self):
        self.ligados -= 1


@pytest.fixture
def mic(monkeypatch):
    falso = MicFalso()
    monkeypatch.setattr(ditar, "_open_mic", falso)
    monkeypatch.setattr(ditar, "_soft_cue", lambda *_: None)
    monkeypatch.setattr(ditar.config, "load", lambda: dict(ditar.config.DEFAULTS))
    yield falso
    falso.liberar.set()


@pytest.fixture
def app(mic):
    d = ditar.Ditador(model=None, language="pt", use_tray=False)
    d.transcritos = []
    d._transcribe = lambda audio: d.transcritos.append(audio.size) or ""
    return d


def _espera(condicao):
    fim = time.time() + 5
    while not condicao():
        assert time.time() < fim, "nao aconteceu a tempo"
        time.sleep(0.005)


def test_atalho_nao_espera_o_microfone(app, mic):
    app.toggle()  # voltaria so depois de liberar, se abrisse o mic na mesma thread
    assert app._state == "starting"
    mic.liberar.set()
    _espera(lambda: app._state == "recording")
    app.toggle()
    _espera(lambda: app._state == "idle")
    assert app.transcritos == [1600]
    assert mic.ligados == 0


def test_segundo_toque_antes_de_ligar_cancela(app, mic):
    app.toggle()
    _espera(lambda: mic.aberturas == 1)
    app.toggle()
    assert app._state == "idle"
    mic.liberar.set()
    _espera(lambda: not app._mic_lock.locked())
    assert (app._state, mic.ligados, app.transcritos) == ("idle", 0, [])


def test_terceiro_toque_grava_com_um_microfone_so(app, mic):
    app.toggle()
    _espera(lambda: mic.aberturas == 1)
    app.toggle()
    app.toggle()
    mic.liberar.set()
    _espera(lambda: app._state == "recording")
    assert mic.ligados == 1


def test_microfone_com_falha_volta_a_ficar_pronto(app, mic):
    mic.erro = RuntimeError("sem microfone")
    mic.liberar.set()
    app.toggle()
    _espera(lambda: app._state == "idle")


def test_soltar_antes_de_ligar_cancela_no_modo_segurar(app, mic, monkeypatch):
    monkeypatch.setattr(ditar.keyboard, "is_pressed", lambda _k: False)
    app.hold_press()
    _espera(lambda: app._state == "idle")
    mic.liberar.set()
    _espera(lambda: not app._mic_lock.locked() and mic.ligados == 0)
    assert app.transcritos == []

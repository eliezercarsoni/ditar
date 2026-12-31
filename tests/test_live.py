from types import SimpleNamespace

import numpy as np

import hud
import live

SR = live.SAMPLE_RATE


def _segundos(n):
    return np.zeros((int(n * SR), 1), dtype=np.float32)


class ModeloFalso:
    """Devolve, em cada chamada, a proxima lista de (texto, fim em segundos)."""

    def __init__(self, *rodadas):
        self.rodadas = list(rodadas)
        self.recebido = []  # duracao do audio de cada chamada, em segundos

    def transcribe(self, audio, **_kw):
        self.recebido.append(audio.size / SR)
        rodada = self.rodadas.pop(0)
        return iter([SimpleNamespace(text=t, end=f) for t, f in rodada]), None


def _previa(modelo, frames):
    return live.LivePreview(modelo, frames, "pt", lambda _t: None)


def test_sem_audio_novo_nao_transcreve():
    frames = []
    modelo = ModeloFalso([(" ola", 1.0)])
    previa = _previa(modelo, frames)
    assert previa.step() is None
    frames.append(_segundos(1))
    assert previa.step() == "ola"
    assert previa.step() is None
    assert modelo.recebido == [1.0]


def test_trecho_fechado_fica_fixo_e_sai_da_conta():
    frames = [_segundos(14)]
    modelo = ModeloFalso([(" Primeira frase.", 10.0), (" segun", 14.0)], [(" Segunda frase.", 5.0)])
    previa = _previa(modelo, frames)
    assert previa.step() == "Primeira frase. segun"
    frames.append(_segundos(1))
    assert previa.step() == "Primeira frase. Segunda frase."
    assert modelo.recebido == [14.0, 5.0]


def test_fala_sem_pausa_respeita_o_teto():
    frames = [_segundos(live.MAX_TAIL_S)]
    modelo = ModeloFalso([(" sem pausa", live.MAX_TAIL_S)], [(" fim", 1.0)])
    previa = _previa(modelo, frames)
    previa.step()
    frames.append(_segundos(1))
    assert previa.step() == "sem pausa fim"
    assert modelo.recebido[1] == 1.0


def test_silencio_longo_e_descartado():
    frames = [_segundos(15)]
    modelo = ModeloFalso([], [(" oi", 1.5)])
    previa = _previa(modelo, frames)
    assert previa.step() == ""
    frames.append(_segundos(1))
    assert previa.step() == "oi"
    assert modelo.recebido[1] == live.SILENCE_KEEP_S + 1


def test_depois_de_parar_nao_entrega_texto():
    previa = _previa(ModeloFalso([(" tarde", 1.0)]), [_segundos(1)])
    previa.stop()
    assert previa.step() is None


def test_hud_mostra_so_as_ultimas_linhas():
    assert hud.last_lines("", 10, len) == []
    assert hud.last_lines("aa bb cc dd ee", 5, len, max_lines=2) == ["cc dd", "ee"]
    assert hud.last_lines("palavragigante ok", 5, len) == ["palavragigante", "ok"]

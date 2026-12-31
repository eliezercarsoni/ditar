"""
Texto ao vivo: enquanto a gravacao roda, transcreve o que ja foi falado e entrega a previa
ao HUD. E so previa — o texto que vai para o app em foco continua saindo da transcricao do
audio inteiro, ao parar, porque o Whisper muda palavras conforme ouve o resto da frase.

Para o custo nao crescer com a duracao, so a "cauda" do audio e retranscrita: os trechos ja
fechados viram texto fixo e saem da conta.
"""

from __future__ import annotations

import sys
import threading
from collections.abc import Callable

import numpy as np

SAMPLE_RATE = 16_000
INTERVAL_S = 0.4        # pausa entre duas previas
MIN_NEW_S = 0.4         # audio novo minimo para valer outra previa
COMMIT_AFTER_S = 12.0   # cauda maior que isso: fixa os trechos ja fechados
MAX_TAIL_S = 24.0       # teto: fixa tudo, mesmo sem pausa na fala
SILENCE_KEEP_S = 1.0    # ao descartar silencio, guarda o fim (pode ser o comeco de uma palavra)


class LivePreview:
    """Uma previa por gravacao. `frames` e a lista que a captura vai preenchendo."""

    def __init__(self, model, frames: list[np.ndarray], language: str | None,
                 on_text: Callable[[str], None]) -> None:
        self._model = model
        self._frames = frames
        self._language = language
        self._on_text = on_text
        self._stop = threading.Event()
        self._fixed = ""       # texto dos trechos ja fechados
        self._offset = 0       # amostras ja cobertas por _fixed
        self._seen = 0         # total de amostras na ultima previa

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self) -> None:
        """Nao espera: a transcricao final disputa a GPU so com o trecho em andamento."""
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.wait(INTERVAL_S):
            try:
                text = self.step()
            except Exception as e:  # a previa nunca pode derrubar o ditado
                print(f"[ditar] texto ao vivo interrompido: {e}", file=sys.stderr)
                return
            if text is not None and not self._stop.is_set():
                self._on_text(text)

    def step(self) -> str | None:
        """Uma rodada: devolve a previa inteira, ou None se nao ha audio novo suficiente."""
        frames = list(self._frames)
        if not frames:
            return None
        audio = np.concatenate(frames, axis=0).flatten()
        if audio.size - self._seen < MIN_NEW_S * SAMPLE_RATE:
            return None
        self._seen = audio.size
        tail = audio[self._offset:]

        found, _info = self._model.transcribe(
            tail,
            language=self._language,
            beam_size=1,
            condition_on_previous_text=False,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
        )
        segments = []
        for seg in found:  # gerador: o trabalho acontece aqui, entao da para parar no meio
            if self._stop.is_set():
                return None
            segments.append(seg)

        preview = _join(self._fixed, *(s.text for s in segments))
        self._commit(segments, tail.size)
        return preview

    def _commit(self, segments: list, tail_size: int) -> None:
        tail_s = tail_size / SAMPLE_RATE
        if tail_s < COMMIT_AFTER_S:
            return
        if not segments:
            self._offset += tail_size - int(SILENCE_KEEP_S * SAMPLE_RATE)
            return
        # o ultimo trecho ainda pode mudar; so entra se a cauda passou do teto
        closed = segments if tail_s >= MAX_TAIL_S else segments[:-1]
        if closed:
            self._fixed = _join(self._fixed, *(s.text for s in closed))
            self._offset += min(int(closed[-1].end * SAMPLE_RATE), tail_size)


def _join(*parts: str) -> str:
    return " ".join(p.strip() for p in parts if p.strip())

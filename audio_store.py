"""
Áudio dos ditados (opcional, desligado por padrão) em %LOCALAPPDATA%\\Ditar\\audio. US-3.3.

WAV 16 kHz mono 16 bits (~2 MB por minuto), com poda por limite de espaço: ao passar dele, os
áudios mais antigos são apagados e o texto do ditado fica no histórico. Nada aqui sai da máquina.
Tudo tolerante a erro e fora da thread do ditado: guardar o áudio nunca pode atrasá-lo.
"""

from __future__ import annotations

import os
import re
import sys
import threading
import time
import wave
from pathlib import Path

import config
import db

AUDIO_DIR = config.CONFIG_DIR / "audio"
SAMPLE_RATE = 16_000
MB = 1024 * 1024

_CHUNK = SAMPLE_RATE * 60  # converte de minuto em minuto p/ nao dobrar a memoria num ditado longo
# <timestamp>-<id do ditado>.wav: da a ordem de idade, e a poda so apaga o que o Ditar gravou
_NAME = re.compile(r"(\d+)-(\d+)\.wav(\.tmp)?", re.ASCII)
_WAV_HEADER = 44  # bytes
_lock = threading.Lock()


def limit_bytes(cfg: dict) -> int:
    """Limite em bytes; valor invalido no config.json vira o padrao (nunca apaga por engano)."""
    try:
        mb = int(cfg["audio_limit_mb"])
        if mb >= 0:
            return mb * MB
    except (KeyError, TypeError, ValueError, OverflowError):
        pass
    return config.DEFAULTS["audio_limit_mb"] * MB


def _files() -> list[tuple[int, int, Path, int]]:
    """[(timestamp, id, caminho, bytes), ...], mais antigos primeiro."""
    out = []
    try:
        for entry in os.scandir(AUDIO_DIR):
            m = _NAME.fullmatch(entry.name)
            if not m:
                continue
            try:
                out.append((int(m[1]), int(m[2]), Path(entry.path), entry.stat().st_size))
            except OSError:
                pass  # apagado no meio da listagem
    except OSError:
        pass  # pasta ainda nao existe
    return sorted(out)


def available() -> set[str]:
    """Nomes dos audios que existem no disco."""
    return {path.name for _ts, _id, path, _size in _files()}


def prune(limit: int) -> None:
    """Apaga os audios mais antigos ate caberem em `limit` bytes; o texto fica no historico."""
    try:
        files = _files()
        total = sum(size for *_, size in files)
        removed = []
        for _ts, _id, path, size in files:
            if total <= limit:
                break
            total -= size
            try:
                path.unlink(missing_ok=True)
                removed.append(path.name)
            except OSError as e:  # em uso: fica para a proxima poda, sem sacrificar um mais novo
                print(f"[ditar] nao consegui apagar audio antigo: {e}", file=sys.stderr)
        db.forget_audio(removed)
    except Exception as e:
        print(f"[ditar] falha na poda dos audios: {e}", file=sys.stderr)


def _write(path: Path, audio) -> None:
    """Grava em .tmp e renomeia no fim: um .wav pela metade nunca aparece no historico."""
    tmp = path.with_name(path.name + ".tmp")
    try:
        with wave.open(str(tmp), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SAMPLE_RATE)
            for i in range(0, audio.size, _CHUNK):
                w.writeframes((audio[i:i + _CHUNK].clip(-1, 1) * 32767).astype("<i2").tobytes())
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def save(dictation_id: int | None, audio) -> None:
    """Guarda o audio (float32 em [-1, 1]) do ditado, se a opcao estiver ligada, e poda."""
    try:
        cfg = config.load()
        if not cfg.get("save_audio") or dictation_id is None:
            return
        limit = limit_bytes(cfg)
        with _lock:
            # maior que o limite inteiro: gravar so serviria para apagar todos os outros
            if audio.size * 2 + _WAV_HEADER <= limit:
                AUDIO_DIR.mkdir(parents=True, exist_ok=True)
                path = AUDIO_DIR / f"{int(time.time())}-{dictation_id}.wav"
                _write(path, audio)
                if not db.set_audio(dictation_id, path.name):
                    path.unlink(missing_ok=True)  # sem registro no historico, ninguem o acharia
            prune(limit)
    except Exception as e:
        print(f"[ditar] nao consegui guardar o audio do ditado: {e}", file=sys.stderr)


def save_async(dictation_id: int | None, audio) -> None:
    """`save` em outra thread: volta na hora, para o ditado ja aceitar o proximo atalho."""
    try:
        threading.Thread(target=save, args=(dictation_id, audio), daemon=True).start()
    except Exception as e:
        print(f"[ditar] nao consegui guardar o audio do ditado: {e}", file=sys.stderr)


def play(name: str) -> None:
    """Toca o audio na saida padrao, sem bloquear. Levanta FileNotFoundError se ja foi apagado."""
    import numpy as np
    import sounddevice as sd

    with wave.open(str(AUDIO_DIR / name), "rb") as w:
        rate, data = w.getframerate(), w.readframes(w.getnframes())
    sd.play(np.frombuffer(data, dtype="<i2"), rate)


def stop() -> None:
    import sounddevice as sd

    sd.stop()

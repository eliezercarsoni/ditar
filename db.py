"""
Histórico de ditados em SQLite, em %LOCALAPPDATA%\\Ditar\\history.db.

sqlite3 é stdlib (empacotado automaticamente). Tudo tolerante a erro: o histórico nunca
pode derrubar o ditado.
"""

from __future__ import annotations

import os
import sqlite3
import time
from pathlib import Path

DB_PATH = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Ditar" / "history.db"


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(DB_PATH), timeout=5)
    c.execute(
        "CREATE TABLE IF NOT EXISTS dictations "
        "(id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, text TEXT, app TEXT, model TEXT, audio TEXT)"
    )
    if "audio" not in {col[1] for col in c.execute("PRAGMA table_info(dictations)")}:
        try:  # banco de antes da US-3.3: so acrescenta a coluna, os registros ficam como estao
            c.execute("ALTER TABLE dictations ADD COLUMN audio TEXT")
        except sqlite3.OperationalError:
            pass  # outro processo migrou no mesmo instante (ou banco ocupado: tenta na proxima)
    return c


def add(text: str, app: str = "", model: str = "") -> int | None:
    """Grava o ditado e devolve o id dele (None se nao gravou)."""
    if not text or not text.strip():
        return None
    try:
        with _conn() as c:
            cur = c.execute(
                "INSERT INTO dictations (ts, text, app, model) VALUES (?, ?, ?, ?)",
                (int(time.time()), text, app, model),
            )
            return cur.lastrowid
    except Exception:
        return None


def set_audio(dictation_id: int, name: str) -> bool:
    """Liga o arquivo de audio ao ditado; False se nao conseguiu."""
    try:
        with _conn() as c:
            cur = c.execute("UPDATE dictations SET audio = ? WHERE id = ?", (name, dictation_id))
            return cur.rowcount == 1
    except Exception:
        return False


def forget_audio(names: list[str]) -> None:
    """Desliga dos ditados os audios apagados; o texto fica."""
    if not names:
        return
    try:
        with _conn() as c:
            c.executemany("UPDATE dictations SET audio = NULL WHERE audio = ?", [(n,) for n in names])
    except Exception:
        pass


def recent(limit: int = 200, query: str = "") -> list[tuple]:
    """Retorna [(ts, text, app, audio), ...] mais novos primeiro; filtra por `query` se dado."""
    try:
        with _conn() as c:
            if query:
                cur = c.execute(
                    "SELECT ts, text, app, audio FROM dictations WHERE text LIKE ? "
                    "ORDER BY id DESC LIMIT ?",
                    (f"%{query}%", limit),
                )
            else:
                cur = c.execute(
                    "SELECT ts, text, app, audio FROM dictations ORDER BY id DESC LIMIT ?",
                    (limit,),
                )
            return cur.fetchall()
    except Exception:
        return []

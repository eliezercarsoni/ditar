"""
HUD do ditado: uma pílula flutuante (sempre no topo) que mostra "Ouvindo…" /
"Escrevendo…" perto do rodapé, e some quando ocioso. Com texto ao vivo (live.py), ela cresce
e mostra o final do que já foi falado.

Coexistencia (o ponto tecnico da fatia 2): o pystray ocupa a thread PRINCIPAL com seu
proprio loop de mensagens; o Tk roda numa THREAD DEDICADA com seu proprio mainloop. Tk
nao e thread-safe, entao a unica comunicacao de fora e `set_state()`/`set_text()` (escrevem um
campo sob lock); todo desenho acontece dentro da thread do Tk, via `after()` lendo esse campo.
"""

from __future__ import annotations

import ctypes
import threading
from collections.abc import Callable
from ctypes import wintypes

LABELS = {  # estado -> (cor da bolinha, rotulo)
    "starting": ("#8e8e93", "Preparando…"),  # o microfone ainda esta ligando
    "recording": ("#e23b3b", "Ouvindo…"),
    "transcribing": ("#e6a028", "Escrevendo…"),
    "speaking": ("#3b82e2", "Lendo…"),  # comando falar (ler selecao)
}
MAX_LINES = 3


def last_lines(text: str, width: int, measure: Callable[[str], int],
               max_lines: int = MAX_LINES) -> list[str]:
    """Quebra o texto em linhas que cabem em `width` e devolve so as ultimas."""
    lines: list[str] = []
    for word in text.split():
        joined = f"{lines[-1]} {word}" if lines else word
        if lines and measure(joined) <= width:
            lines[-1] = joined
        else:
            lines.append(word)
    return lines[-max_lines:]


def _click_through(hwnd: int) -> None:
    """O clique atravessa o HUD: ativa-lo desviaria a colagem do app em foco."""
    user32 = ctypes.WinDLL("user32")
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    gwl_exstyle, ws_ex_transparent = -20, 0x20  # vale porque a janela e "layered"
    style = user32.GetWindowLongW(hwnd, gwl_exstyle)
    user32.SetWindowLongW(hwnd, gwl_exstyle, style | ws_ex_transparent)


class HUD:
    def __init__(self) -> None:
        self._state = "idle"
        self._text = ""
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def set_state(self, state: str) -> None:
        """Thread-safe: chamado pelo daemon; a thread do Tk le e redesenha."""
        with self._lock:
            self._state = state

    def set_text(self, text: str) -> None:
        """Thread-safe: texto ao vivo da gravacao atual ("" volta a pilula simples)."""
        with self._lock:
            self._text = text

    # ------------------------------------------------------------------ Tk thread
    def _run(self) -> None:
        try:
            import tkinter as tk
            from tkinter import font as tkfont
        except Exception:
            return
        try:
            root = tk.Tk()
            root.overrideredirect(True)            # sem barra de titulo
            root.attributes("-topmost", True)
            TRANSP = "#010203"                     # cor "magica" -> vira transparente
            root.configure(bg=TRANSP)
            try:
                root.attributes("-transparentcolor", TRANSP)
            except Exception:
                pass

            PILL_W, PILL_H, R = 210, 54, 18
            TEXT_W, PAD = 520, 20
            cv = tk.Canvas(root, bg=TRANSP, highlightthickness=0)
            cv.pack()
            font = tkfont.Font(root=root, family="Segoe UI", size=12)
            line_h = font.metrics("linespace")

            def draw(color: str, label: str, lines: list[str]) -> None:
                w, h = PILL_W, PILL_H
                if lines:
                    w, h = TEXT_W + 2 * PAD, PILL_H + len(lines) * line_h + 8
                cv.delete("all")
                cv.config(width=w, height=h)
                # retangulo arredondado (pilula escura)
                pts = [
                    R, 0, w - R, 0, w, 0, w, R, w, h - R, w, h,
                    w - R, h, R, h, 0, h, 0, h - R, 0, R, 0, 0,
                ]
                cv.create_polygon(pts, smooth=True, fill="#1c1c1e")
                mid = PILL_H // 2
                cv.create_oval(20, mid - 6, 32, mid + 6, fill=color, outline="")
                cv.create_text(46, mid, text=label, anchor="w", fill="#f2f2f2", font=font)
                cv.create_text(PAD, PILL_H - 6, text="\n".join(lines), anchor="nw",
                               fill="#f2f2f2", font=font)
                sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
                root.geometry(f"{w}x{h}+{(sw - w) // 2}+{sh - h - 80}")

            root.withdraw()
            drawn = {"key": None}  # ultimo (estado, texto) desenhado; None = escondido

            def poll() -> None:
                with self._lock:
                    st, text = self._state, self._text
                if st not in LABELS:
                    if drawn["key"] is not None:
                        root.withdraw()
                        drawn["key"] = None
                else:
                    if st in ("starting", "speaking"):
                        text = ""
                    if drawn["key"] != (st, text):
                        draw(*LABELS[st], last_lines(text, TEXT_W, font.measure))
                        if drawn["key"] is None:
                            root.deiconify()
                            root.update_idletasks()  # o Tk refaz o estilo ao mapear a janela
                            _click_through(int(root.wm_frame(), 16))
                        drawn["key"] = (st, text)
                root.after(100, poll)

            root.after(100, poll)
            root.mainloop()
        except Exception:
            pass

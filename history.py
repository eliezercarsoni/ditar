"""
Janela de Histórico de ditados (Tk). Roda como processo separado (`Ditar --history`),
sem CUDA — mesma estratégia da janela de Configurações.
"""

from __future__ import annotations

import time

import audio_store
import db


def open_history() -> None:
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("Ditar — Historico")
    root.geometry("560x430")
    frm = ttk.Frame(root, padding=12)
    frm.grid(sticky="nsew")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    frm.columnconfigure(0, weight=1)
    frm.rowconfigure(2, weight=1)

    ttk.Label(frm, text="Buscar:").grid(column=0, row=0, sticky="w")
    var_q = tk.StringVar()
    ttk.Entry(frm, textvariable=var_q).grid(column=0, row=1, sticky="we", pady=(2, 8))

    lst = tk.Listbox(frm, activestyle="none")
    lst.grid(column=0, row=2, sticky="nsew")
    sb = ttk.Scrollbar(frm, orient="vertical", command=lst.yview)
    sb.grid(column=1, row=2, sticky="ns")
    lst.config(yscrollcommand=sb.set)

    rows: list[tuple] = []
    status = ttk.Label(frm, text="", foreground="#2a7")

    def refresh() -> None:
        nonlocal rows
        rows = db.recent(300, var_q.get().strip())
        lst.delete(0, tk.END)
        on_disk = audio_store.available()
        rows = [(*row[:3], row[3] if row[3] in on_disk else None) for row in rows]
        for ts, text, app, audio in rows:
            when = time.strftime("%d/%m %H:%M", time.localtime(ts))
            snippet = " ".join((text or "").split())[:80]
            tag = f" - {app[:25]}" if app else ""
            lst.insert(tk.END, f"[{when}{tag}]  {'♪ ' if audio else ''}{snippet}")
        status.config(text=f"{len(rows)} ditado(s)")
        update_play()

    def selected_audio() -> str | None:
        sel = lst.curselection()
        return rows[sel[0]][3] if sel else None

    def update_play(_evt=None) -> None:
        btn_play.state(["!disabled" if selected_audio() else "disabled"])

    def play_sel() -> None:
        name = selected_audio()
        if not name:
            return
        try:
            audio_store.play(name)
            status.config(text="Tocando o áudio do ditado (♪).")
        except FileNotFoundError:
            refresh()
            status.config(text="O áudio deste ditado já foi apagado.")
        except Exception as e:  # noqa: BLE001
            status.config(text=f"Falha ao tocar o áudio: {e}")

    def stop_audio() -> None:
        try:
            audio_store.stop()
        except Exception:
            pass

    var_q.trace_add("write", lambda *a: refresh())

    def copy_sel(_evt=None) -> None:
        sel = lst.curselection()
        if not sel:
            return
        text = rows[sel[0]][1]
        try:
            import pyperclip
            pyperclip.copy(text)
            status.config(text="Copiado para o clipboard.")
        except Exception as e:  # noqa: BLE001
            status.config(text=f"Falha ao copiar: {e}")

    lst.bind("<Double-Button-1>", copy_sel)
    lst.bind("<<ListboxSelect>>", update_play)
    btns = ttk.Frame(frm)
    btns.grid(column=0, row=3, sticky="w", pady=(8, 0))
    ttk.Button(btns, text="Copiar selecionado", command=copy_sel).grid(column=0, row=0)
    btn_play = ttk.Button(btns, text="Ouvir áudio", command=play_sel)
    btn_play.grid(column=1, row=0, padx=(8, 0))
    ttk.Button(btns, text="Parar", command=stop_audio).grid(column=2, row=0, padx=(8, 0))
    ttk.Button(btns, text="Fechar", command=root.destroy).grid(column=3, row=0, padx=(8, 0))
    status.grid(column=0, row=4, sticky="w", pady=(6, 0))

    refresh()
    root.mainloop()


if __name__ == "__main__":
    open_history()

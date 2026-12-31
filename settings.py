"""
Janela de configuracoes do Ditar (Tk). Roda como invocacao SEPARADA (`--settings`),
sem carregar CUDA — evita o conflito Tk+pystray+CUDA no processo do daemon. O daemon
abre esta janela como subprocesso (menu da bandeja → "Configuracoes").

Fatia 1: escolher microfone + ligar/desligar som. (Modo hold/toggle e HUD: fatia 2.)
"""

from __future__ import annotations

import audio_store
import config
import variant
from i18n import LANGUAGE_NAMES, t

MODELS = ["large-v3-turbo", "large-v3", "medium", "small"]


def _input_devices() -> list[tuple[int, str]]:
    import sounddevice as sd

    out = []
    for i, d in enumerate(sd.query_devices()):
        if d.get("max_input_channels", 0) > 0:
            out.append((i, d["name"]))
    return out


def open_settings() -> None:
    import tkinter as tk
    from tkinter import ttk

    cfg = config.load()
    devices = _input_devices()
    langs = [("Português", "pt"), ("English", "en"), (t("settings.language_auto"), "auto")]
    ui_langs = [(t("settings.ui_language_auto"), "auto")] + [(n, c) for c, n in LANGUAGE_NAMES.items()]

    root = tk.Tk()
    root.title(t("settings.title"))
    root.resizable(False, False)
    frm = ttk.Frame(root, padding=16)
    frm.grid()

    ttk.Label(frm, text=t("settings.mic"), font=("Segoe UI", 10, "bold")).grid(
        column=0, row=0, sticky="w"
    )
    options = [t("settings.mic_default")] + [f"[{i}] {n}" for i, n in devices]
    var_mic = tk.StringVar()
    cur = cfg.get("mic_device")
    if cur is None:
        var_mic.set(options[0])
    else:
        var_mic.set(next((o for o in options if o.startswith(f"[{cur}]")), options[0]))
    ttk.Combobox(frm, values=options, textvariable=var_mic, state="readonly", width=50).grid(
        column=0, row=1, sticky="we", pady=(2, 12)
    )

    ttk.Label(frm, text=t("settings.model"), font=("Segoe UI", 10, "bold")).grid(
        column=0, row=2, sticky="w")
    var_model = tk.StringVar(value=str(cfg.get("model", "large-v3-turbo")))
    ttk.Combobox(frm, values=MODELS, textvariable=var_model, state="readonly", width=24).grid(
        column=0, row=3, sticky="w", pady=(2, 2))
    model_hint = t("settings.model_hint_cpu") if variant.IS_CPU else t("settings.model_hint")
    ttk.Label(frm, text=model_hint,
              foreground="#888", wraplength=430, justify="left").grid(
        column=0, row=4, sticky="w", pady=(0, 12))

    ttk.Label(frm, text=t("settings.language"), font=("Segoe UI", 10, "bold")).grid(column=0, row=5, sticky="w")
    lang_labels = [lbl for lbl, _ in langs]
    cur_lang = str(cfg.get("language", "pt")).lower()
    var_lang = tk.StringVar(
        value=next((lbl for lbl, val in langs if val == cur_lang), lang_labels[0]))
    ttk.Combobox(frm, values=lang_labels, textvariable=var_lang, state="readonly", width=24).grid(
        column=0, row=6, sticky="w", pady=(2, 12))

    ttk.Label(frm, text=t("settings.hotkey"), font=("Segoe UI", 10, "bold")).grid(column=0, row=7, sticky="w")
    var_hotkey = tk.StringVar(value=str(cfg.get("hotkey", "ctrl+alt+d")))
    ttk.Entry(frm, textvariable=var_hotkey, width=24).grid(column=0, row=8, sticky="w", pady=(2, 2))
    ttk.Label(frm, text=t("settings.hotkey_hint"),
              foreground="#888").grid(column=0, row=9, sticky="w", pady=(0, 12))

    ttk.Label(frm, text=t("settings.mode"), font=("Segoe UI", 10, "bold")).grid(
        column=0, row=10, sticky="w")
    var_mode = tk.StringVar(value=("hold" if cfg.get("mode") == "hold" else "toggle"))
    ttk.Radiobutton(frm, text=t("settings.mode_toggle"),
                    variable=var_mode, value="toggle").grid(column=0, row=11, sticky="w")
    ttk.Radiobutton(frm, text=t("settings.mode_hold"),
                    variable=var_mode, value="hold").grid(column=0, row=12, sticky="w", pady=(0, 12))

    var_sound = tk.BooleanVar(value=bool(cfg.get("sound", True)))
    ttk.Checkbutton(frm, text=t("settings.sound"), variable=var_sound).grid(
        column=0, row=13, sticky="w"
    )

    var_live = tk.BooleanVar(value=bool(cfg.get("live_text", True)))
    ttk.Checkbutton(frm, text=t("settings.live_text"),
                    variable=var_live).grid(column=0, row=14, sticky="w", pady=(0, 12))

    var_audio = tk.BooleanVar(value=bool(cfg.get("save_audio", False)))
    var_limit = tk.StringVar(value=str(audio_store.limit_bytes(cfg) // audio_store.MB))
    audio = ttk.Frame(frm)
    audio.grid(column=0, row=15, sticky="w", pady=(0, 12))
    audio.columnconfigure(3, weight=1)  # a sobra de largura vai p/ depois do "MB"
    ttk.Checkbutton(audio, text=t("settings.save_audio"), variable=var_audio).grid(column=0, row=0)
    so_numero = (root.register(lambda s: s == "" or (s.isdecimal() and len(s) <= 7)), "%P")
    ttk.Spinbox(audio, from_=0, to=9_999_999, increment=100, textvariable=var_limit, width=8,
                validate="key", validatecommand=so_numero).grid(column=1, row=0, padx=4)
    ttk.Label(audio, text="MB").grid(column=2, row=0)
    ttk.Label(audio, text=t("settings.save_audio_hint"), foreground="#888", wraplength=430,
              justify="left").grid(column=0, row=1, columnspan=4, sticky="w")

    ui_box = ttk.Frame(frm)
    ui_box.grid(column=0, row=16, sticky="w", pady=(0, 12))
    ttk.Label(ui_box, text=t("settings.ui_language"), font=("Segoe UI", 10, "bold")).grid(
        column=0, row=0, sticky="w")
    cur_ui = cfg.get("ui_language")
    var_ui_lang = tk.StringVar(
        value=next((lbl for lbl, val in ui_langs if val == cur_ui), ui_langs[0][0]))
    ttk.Combobox(ui_box, values=[lbl for lbl, _ in ui_langs], textvariable=var_ui_lang,
                 state="readonly", width=24).grid(column=0, row=1, sticky="w", pady=(2, 2))
    ttk.Label(ui_box, text=t("settings.ui_language_hint"), foreground="#888", wraplength=430,
              justify="left").grid(column=0, row=2, sticky="w")

    status = ttk.Label(frm, text="", foreground="#2a7")
    status.grid(column=0, row=18, sticky="w", pady=(8, 0))

    def salvar() -> None:
        sel = var_mic.get()
        cfg["mic_device"] = None if sel == options[0] else int(sel.split("]")[0][1:])
        cfg["sound"] = bool(var_sound.get())
        cfg["live_text"] = bool(var_live.get())
        cfg["save_audio"] = bool(var_audio.get())
        if var_limit.get():
            cfg["audio_limit_mb"] = int(var_limit.get())
        cfg["mode"] = var_mode.get()
        cfg["model"] = var_model.get().strip() or "large-v3-turbo"
        sel_lang = var_lang.get()
        cfg["language"] = next((val for lbl, val in langs if lbl == sel_lang), "pt")
        sel_ui = var_ui_lang.get()
        cfg["ui_language"] = next((val for lbl, val in ui_langs if lbl == sel_ui), "auto")
        hk = var_hotkey.get().strip().lower()
        if hk:
            cfg["hotkey"] = hk
        config.save(cfg)
        audio_store.prune(audio_store.limit_bytes(cfg))  # limite menor vale ja, sem esperar o proximo ditado
        status.config(text=t("settings.saved"))

    btns = ttk.Frame(frm)
    btns.grid(column=0, row=17, sticky="w")
    ttk.Button(btns, text=t("settings.save"), command=salvar).grid(column=0, row=0)
    ttk.Button(btns, text=t("settings.close"), command=root.destroy).grid(column=1, row=0, padx=(8, 0))

    root.update_idletasks()
    x = (root.winfo_screenwidth() - root.winfo_width()) // 2
    y = (root.winfo_screenheight() - root.winfo_height()) // 2
    root.geometry(f"+{x}+{y}")
    root.mainloop()


if __name__ == "__main__":
    open_settings()

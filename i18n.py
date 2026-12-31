"""
Textos da interface em mais de um idioma, sem dependencia externa.

Uso: `t("settings.save")`. As tabelas ficam em STRINGS, uma por idioma; a chave e
"<janela>.<texto>". Valores variaveis vao entre chaves no texto e por nome na chamada:
`t("history.count", n=3)`.

`ui_language` (config.py) escolhe o idioma da INTERFACE. Nao confundir com `language`, que e o
idioma do DITADO.

Para adicionar um idioma ou traduzir uma janela, ver "Translating the interface" em
CONTRIBUTING.md.
"""

from __future__ import annotations

import ctypes
import locale

import config

# Nome de cada idioma escrito no proprio idioma (e assim que aparece no seletor).
LANGUAGE_NAMES = {"pt": "Português", "en": "English"}

STRINGS: dict[str, dict[str, str]] = {
    "pt": {
        "settings.title": "Ditar — Configurações",
        "settings.mic": "Microfone de entrada",
        "settings.mic_default": "(padrão do Windows)",
        "settings.model": "Modelo de voz",
        "settings.model_hint": "turbo = padrão (rápido); large-v3 = +qualidade; medium/small = menos VRAM. "
                               "Trocar o modelo exige reiniciar o Ditar (baixa na 1ª vez).",
        "settings.model_hint_cpu": "small = padrão (rápido); medium = +qualidade; turbo e large-v3 = melhores, mas "
                                   "lentos sem placa NVIDIA. Trocar o modelo exige reiniciar o Ditar "
                                   "(baixa na 1ª vez).",
        "settings.language": "Idioma do ditado",
        "settings.language_auto": "Detectar (auto)",
        "settings.hotkey": "Atalho",
        "settings.hotkey_hint": "ex.: ctrl+alt+d  (evite ctrl+alt+space — é do Claude).",
        "settings.mode": "Modo de ativação",
        "settings.mode_toggle": "Toggle — aperta para iniciar, aperta de novo para parar",
        "settings.mode_hold": "Segurar — segura o atalho enquanto fala, solta para transcrever",
        "settings.sound": "Som suave ao gravar / parar",
        "settings.live_text": "Mostrar o texto enquanto eu falo (precisa de placa NVIDIA)",
        "settings.save_audio": "Guardar o áudio dos ditados, até",
        "settings.save_audio_hint": "O áudio fica só neste computador: nunca é enviado a lugar nenhum.\n"
                                    "Passou do limite, apaga os mais antigos e mantém o texto; 0 apaga todos.",
        "settings.ui_language": "Idioma da interface",
        "settings.ui_language_auto": "Igual ao do Windows",
        "settings.ui_language_hint": "Vale ao reabrir esta janela. O resto do app ainda está só em português.",
        "settings.save": "Salvar",
        "settings.close": "Fechar",
        "settings.saved": "Salvo. Aplica em ~2s; trocar o modelo só vale ao reiniciar o Ditar.",
    },
    "en": {
        "settings.title": "Ditar — Settings",
        "settings.mic": "Input microphone",
        "settings.mic_default": "(Windows default)",
        "settings.model": "Speech model",
        "settings.model_hint": "turbo = default (fast); large-v3 = better quality; medium/small = less VRAM. "
                               "Changing the model requires restarting Ditar (downloads on first use).",
        "settings.model_hint_cpu": "small = default (fast); medium = better quality; turbo and large-v3 = best, but "
                                   "slow without an NVIDIA GPU. Changing the model requires restarting Ditar "
                                   "(downloads on first use).",
        "settings.language": "Dictation language",
        "settings.language_auto": "Detect (auto)",
        "settings.hotkey": "Hotkey",
        "settings.hotkey_hint": "e.g. ctrl+alt+d  (avoid ctrl+alt+space — Claude uses it).",
        "settings.mode": "Activation mode",
        "settings.mode_toggle": "Toggle — press to start, press again to stop",
        "settings.mode_hold": "Hold — hold the hotkey while you speak, release to transcribe",
        "settings.sound": "Soft chime when recording starts / stops",
        "settings.live_text": "Show the text while I speak (requires an NVIDIA GPU)",
        "settings.save_audio": "Keep dictation audio, up to",
        "settings.save_audio_hint": "Audio stays on this computer: it is never sent anywhere.\n"
                                    "Past the limit, the oldest are deleted and the text is kept; 0 deletes all.",
        "settings.ui_language": "Interface language",
        "settings.ui_language_auto": "Same as Windows",
        "settings.ui_language_hint": "Applies when you reopen this window. The rest of the app is still in Portuguese.",
        "settings.save": "Save",
        "settings.close": "Close",
        "settings.saved": "Saved. Applies in ~2s; a new model only loads after restarting Ditar.",
    },
}

_current: str | None = None  # resolvido no primeiro t()


def _windows_locale() -> str | None:
    """Idioma de exibicao do Windows, ex.: "pt_BR"; None se o Python nao conhecer o codigo."""
    langid = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0xFFFF
    return locale.windows_locale.get(langid)


def system_language() -> str:
    """Idioma da interface para `auto`: o do Windows se houver tabela; senao, ingles."""
    try:
        name = _windows_locale()
    except Exception:
        return "pt"  # nao deu para perguntar ao Windows: fica como o app sempre foi
    code = (name or "").split("_")[0]
    return code if code in STRINGS else "en"


def resolve(ui_language: object) -> str:
    """Converte o valor de `ui_language` em idioma com tabela; valor invalido vale `auto`."""
    if isinstance(ui_language, str) and ui_language in STRINGS:
        return ui_language
    return system_language()


def set_language(ui_language: object) -> None:
    """Troca o idioma dos proximos t(). Sem esta chamada, vale o que esta em config.json."""
    global _current
    _current = resolve(ui_language)


def t(key: str, **values: object) -> str:
    """Texto da chave no idioma atual. Se faltar, usa outro idioma; em ultimo caso, a chave."""
    if _current is None:
        set_language(config.load().get("ui_language"))
    text = next((table[key] for table in (STRINGS[_current], *STRINGS.values()) if key in table), key)
    return text.format(**values) if values else text

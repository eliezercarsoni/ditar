"""Camada de plataforma: tudo que depende do sistema operacional no ditado.

`load()` devolve o backend do sistema atual. Sem backend para ele, importar e chamar `load()`
continuam funcionando; o erro (UnsupportedPlatform) so vem ao usar um recurso que falta.

Para portar: crie `plataforma/<sistema>.py` com uma subclasse de `Platform`, escolha-a em `load()`
e liste o modulo em build/ditar.spec. Da para implementar um recurso por vez.

O nome nao e `platform` porque esconderia o modulo `platform` da biblioteca padrao.
"""

from __future__ import annotations

import sys

from plataforma.base import Platform, UnsupportedPlatform

__all__ = ["Platform", "UnsupportedPlatform", "load"]


def load(name: str = sys.platform) -> Platform:
    """Backend para `name` (valores de sys.platform)."""
    if name == "win32":
        from plataforma.windows import WindowsPlatform  # so aqui: puxa keyboard e pyperclip

        return WindowsPlatform(name)
    return Platform(name)

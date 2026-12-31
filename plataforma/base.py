"""Interface que cada sistema operacional implementa. Ver plataforma/__init__.py."""

from __future__ import annotations

from collections.abc import Callable


class UnsupportedPlatform(RuntimeError):
    """O recurso ainda nao existe neste sistema operacional."""


class Platform:
    """Backend sem nada implementado: cada recurso que a subclasse nao cobrir da erro claro."""

    def __init__(self, name: str):
        self.name = name

    def _missing(self, feature: str) -> UnsupportedPlatform:
        issue = 14 if self.name == "darwin" else 13
        return UnsupportedPlatform(
            f"o Ditar ainda nao tem {feature} para este sistema ({self.name}). "
            f"Ver https://github.com/eliezercarsoni/ditar/issues/{issue}"
        )

    # -- atalho global. Teclas no formato do config.json: "ctrl+alt+d" ------
    def add_hotkey(self, hotkey: str, callback: Callable[[], object], on_release: bool = False) -> None:
        """Chama `callback` ao apertar `hotkey` em qualquer app (ou ao soltar, com `on_release`)."""
        raise self._missing("atalho global")

    def remove_hotkeys(self) -> None:
        """Remove todos os atalhos registrados; nao falha se nao houver nenhum."""
        raise self._missing("atalho global")

    def is_pressed(self, key: str) -> bool:
        """True se a tecla ("ctrl", "d"...) esta apertada agora; usado no modo segurar."""
        raise self._missing("leitura do teclado")

    def wait(self) -> None:
        """Bloqueia a thread enquanto os atalhos funcionam (modo sem bandeja)."""
        raise self._missing("atalho global")

    # -- texto e janelas ----------------------------------------------------
    def inject_text(self, text: str) -> None:
        """Insere o texto no app em foco, preservando o clipboard. Falha vai p/ o stderr."""
        raise self._missing("insercao de texto")

    def foreground_app(self) -> str:
        """Titulo da janela em foco; "" se nao der para saber."""
        raise self._missing("deteccao do app em foco")

    # -- processo -----------------------------------------------------------
    def acquire_single_instance(self) -> bool:
        """True se somos a unica instancia do daemon; vale ate o processo terminar."""
        raise self._missing("controle de instancia unica")

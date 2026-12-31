"""
Variante do build: "cuda" (completa, com as DLLs da NVIDIA) ou "cpu" (leve, sem elas).

O build/ditar.spec gera o modulo `build_variant` e o embute nos dois .exe. A variante mora dentro
do executavel, e nao num arquivo ao lado, para que instalar uma variante sobre a outra troque a
identidade junto. Rodando do codigo-fonte o modulo nao existe e vale "cuda".
"""

from __future__ import annotations

try:
    from build_variant import NAME  # type: ignore[import-not-found]
except ImportError:
    NAME = "cuda"

IS_CPU = NAME == "cpu"

# Padroes de cada variante; --device/--model e o config.json continuam mandando.
# O compute_type sai do device: int8_float16 em cuda, int8 em cpu.
DEVICE = "cpu" if IS_CPU else "cuda"
MODEL = "small" if IS_CPU else "large-v3-turbo"

# Trilha de delta (ADR-0004). "update.json" e o nome que os clientes ate a 1.3.10 procuram:
# tem de continuar sendo o da CUDA, senao eles aplicariam o delta da CPU.
UPDATE_JSON = "update-cpu.json" if IS_CPU else "update.json"


def is_own_installer(asset_name: str) -> bool:
    """True se o asset da release e o instalador completo desta variante."""
    name = asset_name.lower()
    return name.endswith(".exe") and name.startswith("ditar-setup-cpu-") == IS_CPU

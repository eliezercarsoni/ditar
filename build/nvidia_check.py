"""
Reconhece binario da NVIDIA pelo caminho e confere que um bundle nao tem nenhum (issue #15).

Uso:
    python build/nvidia_check.py build/dist/Ditar-CPU   # sai com erro se achar algum

O build/ditar.spec usa a mesma regra para filtrar a variante CPU.
"""

import os
import re
import sys

# Pasta nvidia/ (wheels nvidia-*) ou DLL solta. A wheel do ctranslate2 traz uma cudnn64_9.dll
# propria, dentro de ctranslate2/, que so e carregada quando se usa a GPU.
_NVIDIA = re.compile(
    r"(^|/)nvidia[^/]*(/|$)"
    r"|(^|/)(cublas|cudnn|cudart|cufft|cusolver|cusparse|curand|cupti|nvrtc|nvblas|nvcuda|nvjit)[^/]*\.dll$",
    re.IGNORECASE,
)


def is_nvidia(rel_path: str) -> bool:
    return bool(_NVIDIA.search(rel_path.replace("\\", "/")))


def find_nvidia(bundle: str) -> list:
    found = []
    for dp, _, fns in os.walk(bundle):
        found += [os.path.relpath(os.path.join(dp, fn), bundle) for fn in fns]
    return sorted(rel for rel in found if is_nvidia(rel))


def main() -> None:
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit("uso: nvidia_check.py <pasta do bundle>")
    found = find_nvidia(sys.argv[1])
    if found:
        sys.exit("ERRO: binario da NVIDIA no bundle:\n  " + "\n  ".join(found))
    print(f"OK: nenhum binario da NVIDIA em {sys.argv[1]}")


if __name__ == "__main__":
    main()

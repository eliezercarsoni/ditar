# -*- mode: python ; coding: utf-8 -*-
# Bundle do Ditar (R1 "Tem .exe") — PyInstaller onedir, 2 exes (Ditar + Transcrever),
# pasta compartilhada. Ver governance/_specs/R1-tem-exe/design.md.
#
# Build:
#   .venv\Scripts\pyinstaller.exe build\ditar.spec --distpath build\dist --workpath build\work --noconfirm
#   ... e, para a variante leve sem CUDA (issue #15), o mesmo comando com `-- --variant cpu` no fim.
# Saida: build\dist\Ditar (cuda) ou build\dist\Ditar-CPU (cpu).
import argparse
import sys
import sysconfig
from pathlib import Path
from PyInstaller.utils.hooks import collect_dynamic_libs, collect_data_files

PROJ = Path(SPECPATH).parent                       # .../audio
NVIDIA = Path(sysconfig.get_paths()["purelib"]) / "nvidia"

sys.path.insert(0, SPECPATH)
from nvidia_check import is_nvidia

_ap = argparse.ArgumentParser(prog="ditar.spec")
_ap.add_argument("--variant", choices=["cuda", "cpu"], default="cuda")
VARIANT = _ap.parse_args().variant
CPU = VARIANT == "cpu"

# Modulo embutido nos exes; quem le e o variant.py.
GEN = Path(workpath) / f"variant-{VARIANT}"
GEN.mkdir(parents=True, exist_ok=True)
(GEN / "build_variant.py").write_text(f'NAME = "{VARIANT}"\n', encoding="ascii")

# --- DLLs CUDA → _internal\nvidia\<sub>\bin (mesmo layout que o hook do PyInstaller
# usa p/ cublas/cudnn → COLLECT deduplica; cuda_nvrtc o hook NAO pega, entao a coleta
# explicita garante as 3). Frozen: _add_cuda_dlls_to_path() registra esses 3 dirs. ---
cuda_binaries = []
for sub in () if CPU else ("cublas", "cudnn", "cuda_nvrtc"):
    dlls = list((NVIDIA / sub / "bin").glob("*.dll"))
    if not dlls:
        raise SystemExit(f"ERRO: variante cuda sem as DLLs de {sub} em {NVIDIA} (pip install -r requirements.txt)")
    cuda_binaries += [(str(dll), f"nvidia/{sub}/bin") for dll in dlls]

binaries = list(cuda_binaries)
for pkg in ("ctranslate2", "onnxruntime", "av", "sounddevice"):
    binaries += collect_dynamic_libs(pkg)

datas = []
datas += collect_data_files("faster_whisper")      # assets/silero_vad_v6.onnx
datas += collect_data_files("sounddevice")

hiddenimports = ["pystray._win32", "config", "settings", "firstrun", "hud", "live", "version", "updater", "db", "history", "onboarding",
                 "audio_store", "plataforma", "plataforma.base", "plataforma.windows",
                 "variant", "build_variant"]

# `falar` (texto -> voz, Kokoro) fica FORA da release ate revisar a licenca: o espeak-ng
# (fonemas, via espeakng-loader/phonemizer) e GPL-3 e o Ditar e MIT. ditar.py tolera a ausencia.
excludes_falar = ["falar", "falar_norm", "kokoro_onnx", "phonemizer", "espeakng_loader", "num2words"]
# Na CPU, `import nvidia` (transcrever.py) puxaria as wheels de quem as tem instaladas no venv.
excludes = excludes_falar + (["nvidia"] if CPU else [])

# ditar.py é superconjunto de imports do transcrever.py → seu fecho cobre os dois exes.
a = Analysis(
    [str(PROJ / "ditar.py")],
    pathex=[str(GEN), str(PROJ)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=excludes,
    noarchive=False,
)
b = Analysis(
    [str(PROJ / "transcrever.py")],
    pathex=[str(GEN), str(PROJ)],
    excludes=excludes,
    noarchive=False,
)

if CPU:
    # Pega tambem a cudnn64_9.dll que vem dentro da wheel do ctranslate2.
    a.binaries = [e for e in a.binaries if not is_nvidia(e[0])]
    a.datas = [e for e in a.datas if not is_nvidia(e[0])]

pyz_a = PYZ(a.pure)
pyz_b = PYZ(b.pure)

ICON = str(PROJ / "app.ico")
# Ditar = app de bandeja → windowed (console=False); logs vao p/ %LOCALAPPDATA%\Ditar\ditar.log.
# Transcrever = CLI → mantem console p/ ver progresso/tqdm.
exe_ditar = EXE(
    pyz_a, a.scripts, [], exclude_binaries=True,
    name="Ditar", console=False, icon=ICON,
)
exe_transcrever = EXE(
    pyz_b, b.scripts, [], exclude_binaries=True,
    name="Transcrever", console=True, icon=ICON,
)

# Uma pasta só: binaries/datas vêm do fecho do 'a' (cobre ambos). dedup por destino.
coll = COLLECT(
    exe_ditar,
    exe_transcrever,
    a.binaries,
    a.zipfiles,
    a.datas,
    name="Ditar-CPU" if CPU else "Ditar",
)

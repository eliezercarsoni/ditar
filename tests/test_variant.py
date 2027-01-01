from __future__ import annotations

import importlib
import importlib.util
import json
import re
import sys
import zipfile
from pathlib import Path
from types import ModuleType

import pytest

import config
import transcrever
import updater
import variant
import version

BUILD = Path(__file__).resolve().parent.parent / "build"


def load_build_script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, BUILD / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def use_variant(monkeypatch):
    """Recarrega os modulos como se o app viesse do build da variante pedida."""

    def use(name: str) -> None:
        fake = ModuleType("build_variant")
        fake.NAME = name
        monkeypatch.setitem(sys.modules, "build_variant", fake)
        importlib.reload(variant)
        importlib.reload(config)

    yield use
    monkeypatch.undo()
    importlib.reload(variant)
    importlib.reload(config)


@pytest.fixture
def release(monkeypatch):
    """Publica uma release falsa: assets por nome; os .json levam o conteudo."""

    def publish(tag: str, assets: dict[str, dict | None]) -> None:
        def get_json(url: str, timeout: float = 8.0):
            if url == updater.API_LATEST:
                return {"tag_name": tag, "assets": [
                    {"name": n, "browser_download_url": f"https://x/{n}", "size": 10} for n in assets
                ]}
            return assets[url.removeprefix("https://x/")]

        monkeypatch.setattr(updater, "_get_json", get_json)

    return publish


# CPU antes da CUDA de proposito: a ordem dos assets nao pode decidir o instalador.
BOTH = {
    "Ditar-Setup-CPU-1.4.0.exe": None,
    "Ditar-Setup-1.4.0.exe": None,
    "delta-1.4.0.zip": None,
    "delta-cpu-1.4.0.zip": None,
    "update-cpu.json": {"version": "1.4.0", "from_version": "1.3.11", "delta": "delta-cpu-1.4.0.zip"},
    "update.json": {"version": "1.4.0", "from_version": "1.3.10", "delta": "delta-1.4.0.zip"},
}


def test_running_from_source_is_cuda() -> None:
    assert (variant.NAME, variant.DEVICE, variant.MODEL) == ("cuda", "cuda", "large-v3-turbo")


@pytest.mark.parametrize(
    ("name", "device", "model"), [("cuda", "cuda", "large-v3-turbo"), ("cpu", "cpu", "small")]
)
def test_defaults_per_variant(use_variant, monkeypatch, name: str, device: str, model: str) -> None:
    use_variant(name)
    monkeypatch.setattr(sys, "argv", ["transcrever", "a.wav"])
    args = transcrever.parse_args()
    assert (args.device, args.model) == (device, model)
    assert config.DEFAULTS["model"] == model


def test_saved_model_survives_variant_switch(use_variant, monkeypatch, tmp_path: Path) -> None:
    use_variant("cpu")
    path = tmp_path / "config.json"
    path.write_text('{"model": "medium"}', encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_PATH", path)
    assert config.load()["model"] == "medium"


@pytest.mark.parametrize(
    ("name", "from_version", "delta", "installer"),
    [
        ("cuda", "1.3.10", "delta-1.4.0.zip", "Ditar-Setup-1.4.0.exe"),
        ("cpu", "1.3.11", "delta-cpu-1.4.0.zip", "Ditar-Setup-CPU-1.4.0.exe"),
    ],
)
def test_update_stays_on_own_track(
    use_variant, release, name: str, from_version: str, delta: str, installer: str
) -> None:
    use_variant(name)
    release("v1.4.0", BOTH)
    info = updater.check_for_update("1.3.10")
    assert info["from_version"] == from_version
    assert info["delta_url"] == f"https://x/{delta}"
    assert info["installer_url"] == f"https://x/{installer}"


def test_cpu_never_takes_cuda_delta(use_variant, release) -> None:
    use_variant("cpu")
    assets = {k: v for k, v in BOTH.items() if k != "update-cpu.json"}
    release("v1.4.0", assets)
    info = updater.check_for_update("1.3.10")
    assert info["delta_url"] is None
    assert info["installer_url"] == "https://x/Ditar-Setup-CPU-1.4.0.exe"


def test_cpu_ignores_release_without_cpu_assets(use_variant, release) -> None:
    use_variant("cpu")
    release("v1.4.0", {k: v for k, v in BOTH.items() if "cpu" not in k.lower()})
    assert updater.check_for_update("1.3.10") is None


def test_cuda_still_announces_release_without_assets(use_variant, release) -> None:
    use_variant("cuda")
    release("v1.4.0", {})
    assert updater.check_for_update("1.3.10")["version"] == "1.4.0"


@pytest.mark.parametrize(("name", "folder"), [("cuda", "Ditar"), ("cpu", "Ditar-CPU")])
def test_make_delta_output_is_what_the_client_reads(
    use_variant, release, monkeypatch, tmp_path: Path, name: str, folder: str
) -> None:
    make_delta = load_build_script("make_delta")
    monkeypatch.setattr(make_delta, "DIST", str(tmp_path / "dist"))
    monkeypatch.setattr(make_delta, "MANI_DIR", str(tmp_path / "manifests"))
    monkeypatch.setattr(make_delta, "OUT", str(tmp_path / "out"))
    bundle = tmp_path / "dist" / folder
    bundle.mkdir(parents=True)
    (bundle / "igual.dll").write_text("igual", encoding="utf-8")
    exe = bundle / "Ditar.exe"
    for argv in (["1.3.10"], ["1.4.0", "1.3.10"]):
        exe.write_text(argv[0], encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["make_delta.py", "--variant", name, *argv])
        make_delta.main()

    out = {p.name: p for p in (tmp_path / "out").iterdir()}
    release("v1.4.0", {
        n: json.loads(p.read_text(encoding="utf-8")) if n.endswith(".json") else None for n, p in out.items()
    })
    use_variant(name)
    info = updater.check_for_update("1.3.10")
    assert updater._can_delta(info, "1.3.10")
    delta = out[info["delta_url"].removeprefix("https://x/")]
    assert zipfile.ZipFile(delta).namelist() == ["Ditar.exe"]


def test_make_delta_from_installed_folder(monkeypatch, tmp_path: Path) -> None:
    make_delta = load_build_script("make_delta")
    for attr, folder in (("DIST", "dist"), ("MANI_DIR", "manifests"), ("OUT", "out")):
        monkeypatch.setattr(make_delta, attr, str(tmp_path / folder))
    new, old = tmp_path / "dist" / "Ditar", tmp_path / "anterior"
    for folder, exe in ((new, "novo"), (old, "velho")):
        (folder / "_internal").mkdir(parents=True)
        (folder / "_internal" / "igual.dll").write_text("igual", encoding="utf-8")
        (folder / "Ditar.exe").write_text(exe, encoding="utf-8")
    (new / "_internal" / "nova.dll").write_text("nova", encoding="utf-8")
    (old / "unins000.exe").write_text("so do instalador", encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["make_delta.py", "1.4.0", "1.3.10", "--from-dir", str(old)])
    make_delta.main()
    names = zipfile.ZipFile(tmp_path / "out" / "delta-1.4.0.zip").namelist()
    assert sorted(names) == ["Ditar.exe", "_internal/nova.dll"]
    assert (old / "Ditar.exe").read_text(encoding="utf-8") == "novo"

    (old / "_internal" / "igual.dll").write_text("outro", encoding="utf-8")
    with pytest.raises(SystemExit, match="difere da versao nova"):
        make_delta.apply_and_check(
            str(tmp_path / "out" / "delta-1.4.0.zip"), str(old), make_delta.build_manifest(str(new)))


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("_internal\\nvidia\\cublas\\bin\\cublas64_12.dll", True),
        ("nvidia_cublas_cu12-12.9.2.10.dist-info/METADATA", True),
        ("ctranslate2/cudnn64_9.dll", True),
        ("_internal/nvrtc64_120_0.dll", True),
        ("ctranslate2/ctranslate2.dll", False),
        ("ctranslate2/libiomp5md.dll", False),
        ("onnxruntime/capi/onnxruntime.dll", False),
        ("Ditar.exe", False),
    ],
)
def test_is_nvidia(path: str, expected: bool) -> None:
    assert load_build_script("nvidia_check").is_nvidia(path) is expected


def test_installer_version_matches_app() -> None:
    iss = (BUILD / "installer.iss").read_text(encoding="utf-8")
    assert re.search(r'#define MyAppVersion "(.+)"', iss).group(1) == version.VERSION

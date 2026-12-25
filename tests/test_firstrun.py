from __future__ import annotations

from pathlib import Path

import faster_whisper
import pytest
from huggingface_hub import HfApi, constants

import firstrun
import transcrever

REVISION = "a" * 40
SMALL = ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"]
TURBO = ["config.json", "model.bin", "tokenizer.json", "vocabulary.json", "preprocessor_config.json"]


@pytest.fixture(autouse=True)
def hub(tmp_path: Path, monkeypatch) -> Path:
    """Cache do Hugging Face vazio; qualquer consulta a rede derruba o teste."""

    def no_network(*args, **kwargs):
        raise AssertionError("nao deveria consultar a rede")

    cache = tmp_path / "hub"
    monkeypatch.setattr(constants, "HF_HUB_CACHE", str(cache))
    monkeypatch.setattr(HfApi, "repo_info", no_network)
    return cache


def fill_cache(hub: Path, repo: str, files: list[str]) -> Path:
    root = hub / f"models--{repo.replace('/', '--')}"
    snapshot = root / "snapshots" / REVISION
    snapshot.mkdir(parents=True)
    (root / "refs").mkdir()
    (root / "refs" / "main").write_text(REVISION, encoding="utf-8")
    for name in files:
        (snapshot / name).write_bytes(b"fake")
    return snapshot


def loaded_from(monkeypatch, model_name: str) -> str:
    """O que transcrever.load_model entrega ao WhisperModel."""
    seen: list[str] = []
    monkeypatch.setattr(transcrever, "WhisperModel", lambda source, **kwargs: seen.append(source))
    transcrever.load_model(model_name, "cpu", "int8")
    return seen[0]


@pytest.mark.parametrize(
    ("model_name", "repo", "files"),
    [
        ("small", "Systran/faster-whisper-small", SMALL),
        ("large-v3-turbo", "mobiuslabsgmbh/faster-whisper-large-v3-turbo", TURBO),
        ("someone/custom-whisper", "someone/custom-whisper", SMALL),
    ],
)
def test_cached_model_loads_from_disk(hub: Path, monkeypatch, model_name, repo, files) -> None:
    snapshot = fill_cache(hub, repo, files)
    assert firstrun.is_cached(model_name)
    assert loaded_from(monkeypatch, model_name) == str(snapshot)


@pytest.mark.parametrize("model_name", ["small", "someone/custom-whisper", "not-a-model"])
def test_missing_model_loads_by_name(monkeypatch, model_name) -> None:
    assert not firstrun.is_cached(model_name)
    assert loaded_from(monkeypatch, model_name) == model_name


@pytest.mark.parametrize(
    ("model_name", "repo", "files", "missing"),
    [("small", "Systran/faster-whisper-small", SMALL, f) for f in SMALL]
    + [("turbo", "mobiuslabsgmbh/faster-whisper-large-v3-turbo", TURBO, f) for f in TURBO],
)
def test_interrupted_download_loads_by_name(hub: Path, monkeypatch, model_name, repo, files, missing) -> None:
    fill_cache(hub, repo, [f for f in files if f != missing])
    assert not firstrun.is_cached(model_name)
    assert loaded_from(monkeypatch, model_name) == model_name


def test_ensure_model_resumes_interrupted_download(hub: Path, monkeypatch) -> None:
    snapshot = fill_cache(hub, "Systran/faster-whisper-small", ["config.json"])
    downloaded: list[str] = []

    def fake_download(name: str, local_files_only: bool = False) -> str:
        if not local_files_only:
            downloaded.append(name)
        return str(snapshot)

    monkeypatch.setattr(faster_whisper, "download_model", fake_download)
    monkeypatch.setattr(firstrun, "_splash_while", lambda thread, name: thread.join())
    firstrun.ensure_model("small")
    assert downloaded == ["small"]


def test_local_folder_is_used_as_is(tmp_path: Path, monkeypatch) -> None:
    folder = tmp_path / "my-model"
    folder.mkdir()
    firstrun.ensure_model(str(folder))
    assert loaded_from(monkeypatch, str(folder)) == str(folder)

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from transcrever import check_output_collisions, find_input_roots, main, resolve_output_paths


def test_resolve_output_paths_default_next_to_audio(tmp_path: Path) -> None:
    audio = tmp_path / "aula.mp3"
    srt, md = resolve_output_paths(audio, input_root=None, output_dir=None)
    assert srt == tmp_path / "aula.srt"
    assert md == tmp_path / "aula.md"


def test_resolve_output_paths_single_file_with_output_dir(tmp_path: Path) -> None:
    audio = tmp_path / "in" / "aula.mp3"
    out_dir = tmp_path / "out"
    srt, md = resolve_output_paths(audio, input_root=None, output_dir=out_dir)
    assert srt == out_dir / "aula.srt"
    assert md == out_dir / "aula.md"


def test_resolve_output_paths_recursive_preserves_subfolders(tmp_path: Path) -> None:
    root_dir = tmp_path / "in"
    root_dir.mkdir()
    audio = root_dir / "mod1" / "sub" / "aula.mp3"
    out_dir = tmp_path / "out"
    srt, md = resolve_output_paths(audio, input_root=root_dir, output_dir=out_dir)
    assert srt == out_dir / "mod1" / "sub" / "aula.srt"
    assert md == out_dir / "mod1" / "sub" / "aula.md"


def test_skip_existing_checks_output_dir(tmp_path: Path, monkeypatch) -> None:
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    in_dir.mkdir()
    out_dir.mkdir()
    audio = in_dir / "aula.mp3"
    audio.write_bytes(b"fake")
    (out_dir / "aula.srt").write_text("existing", encoding="utf-8")
    (out_dir / "aula.md").write_text("existing", encoding="utf-8")

    called = False

    def fake_load_model(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("load_model should not be called when skipped")

    monkeypatch.setattr("transcrever.load_model", fake_load_model)
    monkeypatch.setattr(
        sys,
        "argv",
        ["transcrever.py", str(audio), "--output-dir", str(out_dir), "--skip-existing"],
    )
    main()
    assert not called


def test_output_collision_detected(tmp_path: Path) -> None:
    a = tmp_path / "dir1" / "aula.mp3"
    b = tmp_path / "dir2" / "aula.mp3"
    out_dir = tmp_path / "out"
    with pytest.raises(ValueError):
        check_output_collisions([(a, None), (b, None)], out_dir)


def test_find_input_roots_multiple_dirs(tmp_path: Path) -> None:
    d1, d2 = tmp_path / "a", tmp_path / "b"
    (d1 / "sub").mkdir(parents=True)
    d2.mkdir()
    f1, f2 = d1 / "sub" / "x.mp3", d2 / "x.mp3"
    single = tmp_path / "y.mp3"
    roots = find_input_roots([d1, d2, single], [f1, f2, single])
    assert roots == {f1: d1.resolve(), f2: d2.resolve(), single: None}

"""Unit tests for the transcription formatters in transcrever.py (issue #1).

Pure formatting functions only: no model, no GPU, no audio. Segments are
faked with types.SimpleNamespace; outputs go to tmp_path.
"""

from types import SimpleNamespace

from transcrever import format_clock, format_srt_timestamp, write_md, write_srt


def seg(start, end, text):
    return SimpleNamespace(start=start, end=end, text=text)


# --- format_srt_timestamp -------------------------------------------------


def test_srt_timestamp_zero():
    assert format_srt_timestamp(0) == "00:00:00,000"


def test_srt_timestamp_negative_clamped_to_zero():
    assert format_srt_timestamp(-5) == "00:00:00,000"


def test_srt_timestamp_rounding_carries_into_seconds():
    # 1.9995 s -> 2000 ms after rounding, i.e. exactly 2 seconds.
    assert format_srt_timestamp(1.9995) == "00:00:02,000"


def test_srt_timestamp_milliseconds():
    assert format_srt_timestamp(1.234) == "00:00:01,234"


def test_srt_timestamp_hours():
    assert format_srt_timestamp(3661.5) == "01:01:01,500"


# --- format_clock ----------------------------------------------------------


def test_clock_zero():
    assert format_clock(0) == "00:00:00"


def test_clock_negative_clamped_to_zero():
    assert format_clock(-30) == "00:00:00"


def test_clock_truncates_fractional_seconds():
    # Unlike format_srt_timestamp, format_clock truncates (int(seconds)).
    assert format_clock(1.9995) == "00:00:01"


def test_clock_hours():
    assert format_clock(3661.9) == "01:01:01"


# --- write_srt --------------------------------------------------------------


def test_write_srt_exact_output(tmp_path):
    path = tmp_path / "out.srt"
    write_srt([seg(0, 1.5, " Ola "), seg(2.0, 3.0, "mundo")], path)
    assert path.read_text(encoding="utf-8") == (
        "1\n00:00:00,000 --> 00:00:01,500\nOla\n\n"
        "2\n00:00:02,000 --> 00:00:03,000\nmundo\n\n"
    )


def test_write_srt_empty_segments(tmp_path):
    path = tmp_path / "out.srt"
    write_srt([], path)
    assert path.read_text(encoding="utf-8") == ""


# --- write_md ---------------------------------------------------------------


def test_write_md_splits_paragraphs_on_pause(tmp_path):
    path = tmp_path / "out.md"
    source = tmp_path / "audio.m4a"
    segments = [
        seg(0.0, 1.0, "Ola"),
        seg(1.2, 2.0, "mundo"),      # gap 0.2 s < 1.5 s: same paragraph
        seg(5.0, 6.0, "Depois"),     # gap 3.0 s >= 1.5 s: new paragraph
    ]
    write_md(segments, path, source=source)
    assert path.read_text(encoding="utf-8") == (
        "# Transcricao: audio.m4a\n\n"
        "**[00:00:00]** Ola mundo\n\n"
        "**[00:00:05]** Depois\n\n"
    )


def test_write_md_skips_empty_segments(tmp_path):
    path = tmp_path / "out.md"
    write_md(
        [seg(0.0, 1.0, "   "), seg(1.0, 2.0, "texto"), seg(2.0, 3.0, "")],
        path,
        source=tmp_path / "audio.m4a",
    )
    assert path.read_text(encoding="utf-8") == (
        "# Transcricao: audio.m4a\n\n**[00:00:01]** texto\n\n"
    )


def test_write_md_respects_custom_pause_threshold(tmp_path):
    path = tmp_path / "out.md"
    segments = [seg(0.0, 1.0, "um"), seg(1.4, 2.0, "dois")]
    write_md(segments, path, source=tmp_path / "audio.m4a", pause_threshold=0.3)
    assert path.read_text(encoding="utf-8") == (
        "# Transcricao: audio.m4a\n\n"
        "**[00:00:00]** um\n\n"
        "**[00:00:01]** dois\n\n"
    )


def test_write_md_empty_segments_header_only(tmp_path):
    path = tmp_path / "out.md"
    write_md([], path, source=tmp_path / "audio.m4a")
    assert path.read_text(encoding="utf-8") == "# Transcricao: audio.m4a\n\n"

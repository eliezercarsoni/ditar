# Contributing to Ditar

Thanks for your interest! Ditar is a small project and every contribution — code, docs,
translations, bug reports with good repro steps — makes a real difference.

Issues and pull requests are welcome in **English or Portuguese**.

## Where to start

- Issues labeled [`good first issue`](https://github.com/eliezercarsoni/ditar/labels/good%20first%20issue)
  are scoped, self-contained and point to the files involved.
- [`help wanted`](https://github.com/eliezercarsoni/ditar/labels/help%20wanted) issues are bigger
  pieces where an extra pair of hands matters most (Linux/macOS support, CI, packaging).
- Have an idea that isn't in an issue? Open a [Discussion](https://github.com/eliezercarsoni/ditar/discussions)
  or an issue first, so we can agree on the approach before you write code.

Comment on an issue to claim it. You can expect a first response on issues and PRs **within 48 hours**.

## Running from source

Requirements: Windows 10/11, Python 3.12. An NVIDIA GPU is optional — use `--device cpu` without one.

```powershell
git clone https://github.com/eliezercarsoni/ditar.git
cd ditar
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

.venv\Scripts\python.exe ditar.py --check               # checks deps and loads the model, then exits
.venv\Scripts\python.exe ditar.py                       # dictation daemon (tray icon)
.venv\Scripts\python.exe ditar.py --device cpu --model small   # lighter, no GPU
.venv\Scripts\python.exe transcrever.py .\some-audio.m4a
```

The first run downloads the Whisper model to `%USERPROFILE%\.cache\huggingface`.
Once cached, it loads from disk only; to pick up a newer model revision, delete its folder there.
User settings live in `%LOCALAPPDATA%\Ditar\config.json`.

## Running tests

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

The formatter tests (`tests/test_transcrever_format.py`) need no GPU, model,
or audio — they use fake segments. CI runs the same suite on every PR.

## Project map

| File | What it does |
|---|---|
| `ditar.py` | Dictation daemon: recording, transcription, activation modes, tray |
| `plataforma/` | OS-specific layer: global hotkey, text injection, foreground app, single instance (Windows today) |
| `transcrever.py` | Batch transcription CLI (`.srt` + `.md`) |
| `live.py` | Live preview: transcribes the recording in progress for the HUD |
| `config.py` | Persistent settings (`config.json`) with defaults |
| `settings.py`, `history.py`, `onboarding.py`, `hud.py` | Tk windows: settings, history, welcome, floating HUD |
| `db.py` | SQLite dictation history |
| `audio_store.py` | Optional dictation audio: saving, pruning, playback |
| `firstrun.py` | Model download on first launch |
| `updater.py` | Release check and delta updates |
| `variant.py` | Which build is running (full CUDA or CPU-only) and its defaults |
| `build/` | PyInstaller spec, Inno Setup script, delta builder (used by `.github/workflows/release.yml`) |
| `falar*.py` | Experimental text-to-speech — **not** shipped in the release (see ADR-0006) |
| `governance/` | Business case, ADRs, specs and roadmap (Portuguese) |

## Pull requests

1. Fork, create a branch from `main` (`fix/…`, `feat/…`, `docs/…`).
2. Keep the change focused: one issue per PR, no unrelated refactors.
3. Test what you touched by running the app from source, and describe how you tested in the PR.
4. Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/)
   (`fix: …`, `feat: …`, `docs: …`), in English or Portuguese.

## Privacy rule

Ditar's promise is that **audio never leaves the machine**. PRs that add network calls beyond
the GitHub release check and the model download need to be discussed in an issue first. Never
commit audio files or transcripts — `.gitignore` blocks them on purpose.

## Code of Conduct

This project follows the [Code of Conduct](CODE_OF_CONDUCT.md). By participating you agree to uphold it.

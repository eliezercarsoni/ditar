# Ditar — 100% local voice dictation and transcription for Windows

**English** · [Português (Brasil)](README.pt-BR.md)

System-wide voice dictation (Wispr Flow style) and batch audio transcription that run
**entirely on your machine**, GPU-accelerated with
[faster-whisper](https://github.com/SYSTRAN/faster-whisper). No cloud, no account, no
subscription — your audio **never leaves your computer**.

- Hold a hotkey, speak, release: the text is typed into whatever app has focus.
- Works with any language Whisper supports; tuned and tested for Portuguese (accents included).
- Batch-transcribe files and folders to `.srt` subtitles and readable `.md` transcripts.
- Delta auto-updates (a few MB, not the 1 GB package), searchable local history, MIT licensed.

## Install (Windows)

From the [latest release](https://github.com/eliezercarsoni/ditar/releases/latest), download the
installer that matches your PC and run it:

| Your PC | Installer | Size | Default model |
|---|---|---|---|
| **No NVIDIA GPU**, or not sure | `Ditar-Setup-CPU-<version>.exe` | ~80 MB | `small` (~500 MB, downloaded on first launch) |
| **NVIDIA GPU** | `Ditar-Setup-<version>.exe` | ~1 GB (bundles the CUDA libraries) | `large-v3-turbo` (~1.5 GB, downloaded on first launch) |

If a release has no `Ditar-Setup-CPU` file yet, use the full installer: it also works without a GPU.

Both install **per user, with no admin prompt**, into `%LocalAppData%\Ditar`, and add Start Menu
and Desktop shortcuts. The CPU build has the same features except live text, which needs the GPU;
you can pick a larger, more accurate (and slower) model in *Settings*.

> **Switching builds:** close Ditar and run the other installer. It replaces the previous one and
> keeps your settings and history, **including the model you had selected**, so review it in
> *Settings*: `small` is the light choice for CPU, `large-v3-turbo` for an NVIDIA GPU.

> The `delta-*.zip` files in a release are incremental updates applied by the app itself
> (see *Automatic updates*) — they **cannot** be used for a fresh install.

> **Windows SmartScreen warning.** The installer is **not code-signed yet**, so Windows shows
> *"Windows protected your PC"*. To continue: **More info → Run anyway**. Free open-source
> signing is on the way ([ADR-0007](governance/adr/0007-code-signing-signpath-foundation.md),
> in Portuguese): the installer will be built on GitHub Actions
> ([#12](https://github.com/eliezercarsoni/ditar/issues/12)) and signed by SignPath Foundation.
> If you'd rather not run the binary, run from source (see *Development*) — it takes three
> commands.

## Voice dictation

> The **Settings** window is available in English and Portuguese; the rest of the interface is
> still in Portuguese, so menu names below are translated. Translating a window is a great first
> contribution: see [how to do it](CONTRIBUTING.md#translating-the-interface).

Ditar lives in the **system tray**. Default hotkey: **`CTRL+ALT+D`** (configurable).

- **Toggle mode** (default): press to start, press again to stop.
- **Hold mode**: hold the hotkey while you speak, release to type.
- A floating **HUD** shows when it is listening and writing; a **soft chime** marks start and stop.
- **Live text**: with an NVIDIA GPU, the HUD shows your words while you speak. It is a preview:
  the text pasted at the end comes from the whole recording. Can be turned off in Settings.
- Text is pasted through the clipboard (robust for accented characters) and your previous
  clipboard is restored. If another app is holding the clipboard, Ditar types the text
  directly (SendInput) — the dictation is never lost.

**Settings** (tray menu → *Settings*): microphone, **speech model**, **dictation language**, sound
on/off, live text, dictation audio, mode (hold/toggle), hotkey and **interface language** (follows Windows by
default; applies when a window is reopened). Mic, sound, dictation language, live text and dictation audio apply immediately; mode and
hotkey within seconds; **changing the model requires restarting Ditar** (and downloads the new
model on first use).

**Keep the audio (optional, off by default)**: Ditar can also save the audio of each dictation, so
you can listen to it again in the *History* window (items marked ♪). The files are WAV (~2 MB per
minute) in `%LocalAppData%\Ditar\audio` and never leave your computer. You set the space limit
(500 MB by default, about 4.5 hours of speech); past it, the oldest audio is deleted and the text
stays. Turning the option off keeps what was already saved; to delete it all, set the limit to 0.

> To type into apps running **as administrator**, Ditar must also run as administrator
> (a Windows keyboard-hook limitation). Regular apps work without elevation.

## Batch transcription (CLI)

`Transcrever.exe` (installed alongside, in `%LocalAppData%\Ditar`) transcribes files and folders:

```powershell
Transcrever .\meeting.m4a                # one file
Transcrever "C:\audio\inbox"             # a whole folder
Transcrever -r .\folder-with-subfolders  # include subfolders
Transcrever --skip-existing .\batch      # skip files already transcribed
Transcrever --language en .\talk.mp3     # language code, or 'auto' to detect (default: pt)
Transcrever --output-dir .\out .\batch   # write .srt and .md under PATH
```

Output goes next to each audio file: `<name>.srt` (subtitles) and `<name>.md` (paragraphs split
on pauses). Any format ffmpeg can read works (`.ogg`, `.mp3`, `.m4a`, `.wav`, `.opus`, `.flac`, …). With `--output-dir PATH`, `.srt` and `.md` are written under `PATH` (mirroring subfolders with `-r`, and `--skip-existing` checks the output dir).

## Automatic updates

The app checks the [releases page](https://github.com/eliezercarsoni/ditar/releases) and lets you
know when a new version is out (tray menu → *Check for updates*). Updates are **deltas**: only
the files that changed are downloaded (a few MB, not the whole package); Ditar closes, updates
and restarts on its own. The CPU and the full build each follow their own updates.

## Performance

With the full build on an RTX 3050 6 GB: **~16× faster than real time** (1 h of audio in ~4 min). Default model
`large-v3-turbo` (CUDA, `int8_float16`), quality on par with Whisper large-v3.

## Troubleshooting

- **Dictation types nothing** → the right microphone may not be the Windows default. Pick it in
  *Settings → Microphone* and test.
- **Wrong accents in the `.md`** → the file is UTF-8; open it in an editor using UTF-8.
- **CLI output varies between runs / hallucinates at the end** → the CUDA default is
  `int8_float16` (deterministic). To force the old behavior: `Transcrever --compute-type float16`.
- **Out of VRAM** → `Transcrever --model medium`, or close other GPU-heavy apps.

## Development

Stack: Python 3.12 + faster-whisper/CTranslate2 (CUDA through the `nvidia-*` wheels),
`sounddevice`, `keyboard`, `pystray`, Tk. Packaged with **PyInstaller** (`build/ditar.spec`) and
**Inno Setup** (`build/installer.iss`); delta updates via `build/make_delta.py`. The *Release
build* workflow (`.github/workflows/release.yml`) builds both installers on GitHub Actions; for
the CPU build locally, use `pyinstaller build\ditar.spec … -- --variant cpu` and
`ISCC.exe /DCPU build\installer.iss`.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe ditar.py                      # dictation daemon
.venv\Scripts\python.exe ditar.py --device cpu         # no NVIDIA GPU
.venv\Scripts\python.exe transcrever.py <file|folder>  # batch transcription
```

Contributions are welcome — start with [CONTRIBUTING.md](CONTRIBUTING.md) and the
[`good first issue`](https://github.com/eliezercarsoni/ditar/labels/good%20first%20issue) label.
Project governance (business case, ADRs, specs, roadmap — in Portuguese) lives in
[`governance/`](governance/).

## License

[MIT](LICENSE).

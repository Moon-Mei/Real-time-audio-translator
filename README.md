# JP Live Subtitles

A Windows app that listens to your PC's audio and shows English subtitles for speech in Japanese and other languages in a floating bar on top of your screen. It is being built for YouTube livestreams that have no subtitles, mainly VTuber and gaming streams. Japanese is the first language being tested.

Status: early development. The subtitle bar works when run from source. There is no installer yet.

## What version 1 will do

- Translate Japanese and other languages to English on your own PC, with no API key
- Handle code-switching between a main language you pick (Japanese by default) and English
- Work offline after the speech model has been downloaded once
- Show each subtitle when the speaker finishes a sentence
- Let you drag the subtitle bar, resize the text and change its opacity
- Keep a history of recent lines
- Start, stop and hide with global hotkeys
- Install from a single `.exe` file

The target delay is 3 seconds or less after the speaker stops, on a laptop with an RTX 3050 Ti (4 GB). This has not been measured yet.

## How it will work

```
System audio (WASAPI loopback)
  -> Silero VAD finds the end of each sentence
  -> Whisper decides whether each sentence is in the main language or English
  -> Main language is translated to English, English is written as spoken
  -> PySide6 draws the subtitle bar
```

Audio is processed on your PC and is not uploaded.

## Run from source

Needs Python 3.11. Run these in PowerShell inside this folder:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Download a model first, see [MODELS.md](MODELS.md). `main.py` opens the subtitle bar and starts listening to your default speakers. The buttons are in Vietnamese for now: Bật/Tắt turns translation on and off, Khóa hides the buttons and lets clicks pass through. Unlock from the tray icon. After changing speakers or headphones, turn it off and on again.

Useful options:

- `--model models/faster-whisper-medium` uses another model. The default is `large-v3`
- `--lang ko` sets the main language, `ja` by default
- `--file video.mp4 --minutes 5` measures speed on the first 5 minutes of a file

## Requirements

- Windows 10 or 11
- An NVIDIA GPU, tested only on an RTX 3050 Ti with 4 GB of memory. The app does not run without one
- 3.1 GB of disk space for the default model, plus about 1 GB for the NVIDIA libraries

See [MODELS.md](MODELS.md) for model downloads (in Vietnamese).

## Known limits

- English is the only output language.
- Only the main language and English are detected. Other languages will come out wrong.
- The language is chosen per sentence, so a sentence that mixes both may be partly wrong.
- Translation quality differs between languages.
- Names, slang and shouting will often be translated wrongly.
- Whisper can invent text when it hears only music or game sounds.
- The app hears everything the PC plays, including notifications.
- Games in exclusive fullscreen mode may cover the subtitle bar.

## Planned after version 1

- Optional online translation
- Saving subtitles as `.srt`

## License

The project will be released under the MIT License. The Whisper models listed in [MODELS.md](MODELS.md) are also published under MIT.

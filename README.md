# Real-time Audio Translator

A Windows app that listens to your PC's audio and shows English subtitles for Japanese speech (and other languages) in a floating bar on top of your screen. It is made for YouTube videos and livestreams that have no subtitles, mainly VTuber and gaming streams.

Everything runs on your own PC. There is no API key, and audio is never uploaded.

## Install

You need Windows 10 or 11 and an NVIDIA GPU. It has only been tested on an RTX 3050 Ti laptop with 4 GB of memory.

1. Get `RealTimeAudioTranslator-Setup.exe` from the [Releases page](https://github.com/Moon-Mei/Real-time-audio-translator/releases) and run it. Windows may warn about an unknown publisher, because the file is not code-signed.
2. Open the app and press Download. It fetches the speech model once (3.1 GB, from Hugging Face). After that the app works offline.
3. Play a video. Subtitles appear when the speaker finishes a sentence.

## Use

| Control | What it does | Hotkey |
|---|---|---|
| Start / Stop | Turns translation on and off | Ctrl+Shift+F8 |
| Show or hide the bar (tray icon) | Hides the bar, translation keeps running | Ctrl+Shift+F9 |
| Lock | Hides the buttons and lets clicks pass through | Ctrl+Shift+F10 |
| Language list | The main language being spoken. English is always understood too | |
| A− / A+ and slider | Text size and background opacity | |
| History | The last 1000 lines, until you close the app | |

Drag the bar to move it. Its position, text size, opacity and language are saved when you quit.

After changing speakers or headphones, press Stop and then Start.

## How it works

```
System audio (WASAPI loopback)
  -> Silero VAD finds the end of each sentence
  -> Whisper large-v3 decides: main language or English?
  -> Main language is translated to English, English is written as spoken
  -> Lines that look made up (music, noise) are dropped
  -> PySide6 draws the subtitle bar
```

## Measured on an RTX 3050 Ti laptop

| Test | Result |
|---|---|
| Delay on a real Japanese livestream, 38 sentences | 1.8 s typical, 2.2 s longest |
| One hour of looped speech, fed 5 times faster than real time | 664 lines, no errors, no memory growth |
| GPU memory | about 1.7 GB |

The delay is counted from the end of the sentence and includes about 0.5 s of waiting to be sure the speaker has stopped.

## Known limits

- Translation is rough. Expect to follow the topic, not every line. Names, slang, shouting and people talking over each other are often wrong.
- English is the only output language. Japanese is the only main language that has been tested on real videos.
- The language is chosen per sentence, so a sentence that mixes both may be partly wrong.
- Some made-up lines still get through when there is only music or game sound, and the filter can drop a real line.
- The app hears everything the PC plays, including ads and notifications.
- Games in exclusive fullscreen mode may cover the bar.

## Run from source

Needs Python 3.11 and Git. In PowerShell:

```powershell
git clone https://github.com/Moon-Mei/Real-time-audio-translator.git
cd Real-time-audio-translator
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

- `--lang ko` sets the main language
- `--model <folder>` uses another faster-whisper model, see [docs/MODELS.md](docs/MODELS.md) (in Vietnamese)
- `--file video.mp4 --minutes 5` prints the translation of a file and measures speed
- `python test_app.py` runs the tests

To build the installer, install `pyinstaller` in the venv and [Inno Setup 6](https://jrsoftware.org/isinfo.php), then run `packaging\build.ps1`.

## License

[MIT](LICENSE). The installer also contains third-party software, listed in [THIRD_PARTY.md](THIRD_PARTY.md).

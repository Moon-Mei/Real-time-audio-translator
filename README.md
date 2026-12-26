# JP Live Subtitles

A Windows app that listens to your PC's audio and shows English subtitles for speech in Japanese and other languages in a floating bar on top of your screen. It is being built for YouTube livestreams that have no subtitles, mainly VTuber and gaming streams. Japanese is the first language being tested.

Status: planning. There is no working code or download yet.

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

## Requirements

- Windows 10 or 11
- An NVIDIA GPU with 4 GB of memory is recommended
- PCs without an NVIDIA GPU will use a smaller model, with slower and less accurate subtitles
- 0.5 to 3.1 GB of disk space for the model, depending on which one you choose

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

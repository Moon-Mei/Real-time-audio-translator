# Instructions for Claude

Read this whole file and [docs/FLOW.md](docs/FLOW.md) before working. The code must follow the diagram in FLOW.md. This file records the decisions made with the user since 2026-12-25. Opus plans, Sonnet writes most of the code. When a new request from the user differs from this file, follow the request and then update the file.

## Current status

Last updated: 2026-12-26

- All version 1 features are done. The user has pushed `main` and the tag `v1.0.0` to https://github.com/Moon-Mei/Real-time-audio-translator. The tag `day2` is the older version, kept for rollback.
- Left to do: try long streams and fullscreen, try another PC, record a demo. Do not push without the user's approval.
- Run the tests: `.venv\Scripts\python.exe test_app.py` (kept on this PC only, not in the GitHub repo)
- Measure on a file: `.venv\Scripts\python.exe main.py --file <video> --minutes 5`
- Build the installer: `packaging\build.ps1`, needs PyInstaller and Inno Setup 6

At the end of each session, update this section and add a line to the Log at the end of the file.

## Goal

A Windows app that listens to system audio and shows English subtitles for speech in Japanese and other languages in a floating bar. It is for YouTube videos and livestreams without subtitles, mainly VTuber and gaming streams.

The user wants to use the app every day and show the repo in their profile. The app must be easy enough for people who cannot code to install.

## Decisions made by the user

| Topic | Decision |
|---|---|
| Input | Speech from audio, not YouTube's subtitles |
| Type of app | Floating subtitle bar on Windows |
| Processing | Fully offline in version 1, both recognition and translation |
| Languages | Many languages to English, Japanese tested first. English is the only output, with no Vietnamese output or intermediate step |
| Language detection | Two languages: a main one (chosen by the user, Japanese by default) and English, to handle code-switching |
| Hardware | NVIDIA GPUs only. On a CPU, `small` took about 6.7 seconds per sentence, which is too slow |
| Default model | `large-v3` |
| Display | Show a line only when the sentence has ended, no partial text |
| Priority | Speed, 1-3 seconds of delay |
| Required features | .exe installer, history of previous lines, global hotkeys |
| Repo | Public, MIT license |
| Repo language | English for documents, code comments and the interface |

The user has heard about the Chrome extension and online API options and chose the ones above. Do not change them on your own.

## Technical choices, can change if measurements call for it

| Part | Choice |
|---|---|
| Language | Python 3.11 |
| Audio capture | PyAudioWPatch (WASAPI loopback) |
| End of sentence | Silero VAD |
| Recognition and translation | faster-whisper, `detect_language`, then `translate` or `transcribe` |
| Interface | PySide6 |

- Whisper outputs English directly, so one model is enough.
- For each sentence, call `detect_language` and compare only the main language with `en` in `all_language_probs`. If the main language wins, use `task="translate"`. If `en` wins, use `task="transcribe"`. Always set `language`.
- Do not use the built-in `multilingual=True` flag, because it is not limited to two languages.
- Very short clips are easy to misdetect. When the two probabilities are close, prefer the main language.
- A sentence that mixes both languages is handled as one language. Quality for these has not been measured.
- Do not use `large-v3-turbo` for translation. It was not trained for it.
- Long speech is cut at the nearest pause, with an 8 second limit.
- Capture, recognition and interface run in separate threads joined by a queue. When recognition falls behind, drop the oldest sentence so the delay does not build up.
- The bar has two modes: locked lets clicks pass through, unlocked can be dragged.

## The user's PC

- RTX 3050 Ti Laptop, 4 GB of VRAM
- i7-12700H, 16 GB of RAM, Windows 11
- Python 3.11.9 and Git installed
- No ffmpeg or GitHub CLI

The GPU works with `nvidia-cublas-cu12` installed by pip, with no separate CUDA install. It is pinned to 12.9.2.10 because 12.9.3.13 has no Windows file. `translate.py` adds the DLL folder to PATH. The package takes about 750 MB unpacked.

## Out of scope for version 1

Do not add these on your own:

- Output in any language other than English, including Vietnamese
- Online APIs
- Bilingual subtitles
- Saving `.srt` files
- Translating text on screen (OCR)
- Reading translations aloud
- PCs without an NVIDIA GPU
- Mac and Linux

## Left for the user

- [ ] Watch a long stream, try fullscreen video, and write down problems
- [ ] Install on another PC with an NVIDIA GPU
- [ ] Record a demo video

## Version 1 is good enough when

- Most lines appear within 3 seconds after the speaker stops, on the user's PC.
- It runs for 1 hour without freezing.
- Reading the subtitles is enough to follow the main points of a stream.

## Working with the user

- Reply in Vietnamese and keep it short. Write everything in the repo in English.
- The user reads Python fairly well and knows how to use GitHub. After each part, briefly explain what the code does.
- When there is a lot to ask, ask one question at a time.
- Ask before downloading models, pushing to GitHub or adding features.
- Report real measurements. If something was not measured, say so.
- Use only models and libraries that fit an MIT release. PySide6 is LGPL, so check its terms when packaging.

## When to stop and suggest asking Opus

- A decision above needs to change.
- Packaging the `.exe` with the GPU libraries still fails after 2 different attempts.

## Known traps

- Do not package the `av` library: the pip build includes x264 and x265 (GPL). `audio.py` has its own `Resampler`, and `main.py` replaces `av` with an empty module in the `.exe`.
- In `run()`, settings must be saved before `os._exit(0)`.
- WASAPI loopback sends nothing while the PC is silent, so `system_audio()` fills in silence.
- YouTube ads can end up in measurements. Look at screenshots before trusting the numbers.
- The browser inside the Claude app does not play sound to the audio device. To measure live audio, open the video in another browser.
- Two-step translation (Whisper writes Japanese, FuguMT or OPUS-MT translates) was tried on two clips. FuguMT was better on about 6 sentences, Whisper on about 4, and the rest were equal. It is not worth adding a step that only works for Japanese.

## Measurements on real videos (2026-12-26)

210 seconds of live audio from 4 hololive clips sent by the user, 41 sentences, RTX 3050 Ti, int8_float16. Times include language detection and translation, but not the 0.5-0.7 seconds of waiting for the sentence to end.

| Model | Median (per video) | Longest | Quality |
|---|---|---|---|
| small | 0.28-0.47 s | 0.71 s | Often completely wrong |
| medium | 0.49-0.56 s | 1.06 s | Mostly understandable, wrong on names and shouting |

Second run on the same day, `medium` next to `large-v3`, 200 seconds, 38 sentences. The two models took turns, so `medium` was slower than in the first run.

| Model | Median (per video) | Longest | VRAM | Quality |
|---|---|---|---|---|
| medium | 0.50-0.76 s | 1.22 s | 0.9 GB | As above |
| large-v3 | 0.82-0.88 s | 1.36 s | 1.7 GB | Slightly better on clear speech, still makes up text on noise, once produced meaningless Vietnamese |

- Claude judged the quality from the Japanese text written by Whisper itself (`medium` in the first run, `large-v3` in the second). These two runs were not compared with the subtitles in the clips.
- All three models make up lines such as "Thank you for watching!" on music or sound effects, usually in clips of about 1 second. `is_made_up` in `translate.py` now filters these.

## Log

- 2026-12-25: agreed on the scope, wrote README.md, CLAUDE.md and MODELS.md. No code yet.
- 2026-12-25: the user changed the scope to many languages into English and dropped Vietnamese output.
- 2026-12-25: the user chose two-language detection (main and English) to handle code-switching.
- 2026-12-26: added FLOW.md, the app's flow diagram.
- 2026-12-26: wrote the terminal version. With Windows text-to-speech, `medium` took about 0.5-0.7 seconds per short sentence, about 0.2 of it for language detection.
- 2026-12-26: measured `small` and `medium` on 4 clips. `medium` was clearly better and still fast enough.
- 2026-12-26: measured `large-v3` next to `medium`. Slightly better, about 0.1-0.3 seconds slower per sentence, still within the target.
- 2026-12-26: the user chose `large-v3` as the default.
- 2026-12-26: the user limited the app to PCs with an NVIDIA GPU. CPU mode was removed.
- 2026-12-26: built the floating bar and a trial package. The terminal output was removed, `--file` stayed for measuring.
- 2026-12-26: the user asked for everything to be finished in one day and let Claude decide. Added history, hotkeys Ctrl+Shift+F8/F9/F10, saved settings, main language choice, model download, made-up text filter and installer. The interface changed to English.
- 2026-12-26: measured on a real livestream opened by the user, 38 sentences in about 2.5 minutes: median delay 1.75 seconds, p95 2.19, longest 2.24. This includes 0.5 seconds of waiting for the sentence to end. The PC was also installing and compressing files, so it may have been slower than usual. No sentence was dropped by the queue or the filter.
- 2026-12-26: endurance run with 1 hour of audio (4 text-to-speech sentences repeated, 5 times faster than real time): 664 lines, 0 errors, no memory growth.
- 2026-12-26: the `is_made_up` thresholds come from 2 hololive clips (32 sentences). It dropped 6 lines, and all 6 were wrong compared with the clips' own subtitles. Not tested on other clips apart from the livestream above.
- 2026-12-26: the installer is 595 MB. Tested: install, launch, hotkeys, lock, hide, saved settings, second launch, uninstall. Interrupted downloads resume, tested on the first 58 MB only. The full 3.1 GB has not been downloaded through the app.
- 2026-12-26: moved packaging files to `packaging/` and extra documents to `docs/`.
- 2026-12-26: renamed the app to "Real-time Audio Translator" to match the GitHub repo and merged its history. The user pushed `main` and tagged `v1.0.0`.
- 2026-12-26: translated all documents, code comments and messages to English at the user's request.
- 2026-12-26: the user removed `test_app.py` from the GitHub repo. It stays on this PC and is listed in `.gitignore`.

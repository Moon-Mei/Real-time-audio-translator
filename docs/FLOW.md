# How the app flows

The code follows this diagram. To change the flow, change the diagram first, then the code.

```mermaid
flowchart TD
    subgraph START["Startup"]
        A1["Open the app"] --> A2{"NVIDIA GPU?"}
        A2 -->|No| A4["Say that a GPU is needed<br/>and stop"]
        A2 -->|Yes| A3{"Model on this PC?"}
        A3 -->|No| A6["User presses Download<br/>gets large-v3, 3.1 GB"]
        A3 -->|Yes| A5["Load the model"]
        A6 --> A5
    end

    subgraph T1["Thread 1: capture"]
        B1["Get system audio<br/>PyAudioWPatch"] --> B2["Convert to 16 kHz mono"]
        B2 --> B3{"Sentence ended, or<br/>longer than 8 seconds?<br/>Silero VAD"}
        B3 -->|Not yet| B1
    end

    Q[["Sentence queue<br/>drops the oldest when full"]]

    subgraph T2["Thread 2: recognition and translation (faster-whisper)"]
        C1{"Main language<br/>or English?"}
        C1 -->|"Main (Japanese by default)"| C2["translate<br/>into English"]
        C1 -->|English| C3["transcribe<br/>as spoken"]
        C2 --> C4{"Made up from music<br/>or game sound?"}
        C3 --> C4
        C4 -->|Yes| C5["Drop"]
    end

    subgraph T3["Thread 3: interface (PySide6)"]
        D1["Floating subtitle bar"]
        D2["History"]
        D3["Buttons and hotkeys<br/>start/stop, show/hide"]
    end

    A5 --> B1
    B3 -->|Yes| Q
    Q --> C1
    C4 -->|No| D1
    C4 -->|No| D2
    D3 -.->|Start/Stop| B1
```

## Where each part lives

| Part | File |
|---|---|
| Capture, sentence splitting | `audio.py` |
| Language choice, translation, made-up text filter | `translate.py` |
| Subtitle bar, buttons, history | `overlay.py` |
| Global hotkeys | `hotkeys.py` |
| Saved settings | `settings.py` |
| Finding and downloading the model | `model.py` |
| Startup | `main.py`, `overlay.py` |
| Packaging, installer | `packaging/build.ps1`, `packaging/installer.iss` |

## Delay

Counted from the moment the speaker stops until the subtitle appears: waiting for the VAD to confirm the end of the sentence, waiting in the queue, detecting the language, then translating. The target is 3 seconds or less in total.

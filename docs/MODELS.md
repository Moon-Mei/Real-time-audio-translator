# Speech models

You normally don't need this page. The app downloads `large-v3` when you press Download on first launch, and stores it in `%LOCALAPPDATA%\RealTimeAudioTranslator\models`. The steps below are for running from source with a model you download yourself.

The project uses Whisper models converted to the faster-whisper format by Systran. All three are free, need no account and use the MIT license.

| Model | Link | Size | When to use |
|---|---|---|---|
| small | [Systran/faster-whisper-small](https://huggingface.co/Systran/faster-whisper-small/tree/main) | 0.5 GB | Fastest, but often wrong |
| medium | [Systran/faster-whisper-medium](https://huggingface.co/Systran/faster-whisper-medium/tree/main) | 1.5 GB | Faster and lighter than the default |
| large-v3 | [Systran/faster-whisper-large-v3](https://huggingface.co/Systran/faster-whisper-large-v3/tree/main) | 3.1 GB | Default, uses about 1.7 GB of VRAM |

An NVIDIA GPU is required. Only `large-v3` is needed, the other two are optional.

There is no separate link for the compressed (int8) version. faster-whisper compresses the model when it loads it, so download the files above.

## Option 1: download with a command

Follow "Run from source" in the [README](../README.md) first. Then, in PowerShell inside the project folder:

```powershell
.\.venv\Scripts\hf.exe download Systran/faster-whisper-large-v3 --local-dir models/faster-whisper-large-v3
```

For another model, replace `large-v3` with `small` or `medium` in both places, and start the app with `--model models/faster-whisper-medium`.

## Option 2: download with a browser

1. Open a link in the table.
2. Press the download icon next to each file you need.
3. Put the files in the folder shown below and keep their names.

`small` and `medium` need 4 files:

```
models/faster-whisper-medium/
  config.json
  model.bin
  tokenizer.json
  vocabulary.txt
```

`large-v3` needs 5 files:

```
models/faster-whisper-large-v3/
  config.json
  model.bin
  preprocessor_config.json
  tokenizer.json
  vocabulary.json
```

## Check the download

`model.bin` should be close to these sizes. A much smaller file means the download did not finish.

| Model | model.bin |
|---|---|
| small | 484 MB |
| medium | 1,528 MB |
| large-v3 | 3,087 MB |

Windows Explorer uses a different unit, so it shows numbers about 5-7% smaller.

## Easy mistakes

- `openai/whisper-medium` and other OpenAI repos use a different format that faster-whisper cannot open directly.
- `large-v3-turbo` is fast but was not trained to translate into English.
- Models ending in `.en` only understand English.

Do not put the `models` folder on GitHub. GitHub blocks files larger than 100 MB.

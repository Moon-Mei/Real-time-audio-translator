# Third-party software in the installer

The app's own code is under the MIT License (see LICENSE). The installer also contains:

| Component | License |
|---|---|
| Python 3.11 | PSF License |
| Qt 6 and PySide6 (Essentials) | LGPL-3.0 |
| faster-whisper, CTranslate2, ONNX Runtime | MIT |
| Silero VAD model (inside faster-whisper) | MIT |
| huggingface_hub, hf-xet, tokenizers | Apache-2.0 |
| PyAudioWPatch | Apache-2.0 |
| PortAudio (inside PyAudioWPatch) | MIT |
| NumPy | BSD-3-Clause and others |
| NVIDIA cuBLAS | NVIDIA CUDA Toolkit EULA |
| PyInstaller bootloader | GPL-2.0 with an exception that allows any license for bundled apps |

Qt and PySide6 are used unmodified as separate DLL files in `_internal\PySide6`. You can replace them with your own compatible build. Source code: https://code.qt.io/cgit/pyside/pyside-setup.git and https://code.qt.io/cgit/qt/

The Whisper large-v3 model (MIT, OpenAI, converted by Systran) is not in the installer. The app downloads it from Hugging Face after you press Download.

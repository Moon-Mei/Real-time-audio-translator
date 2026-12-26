"""Thread 2: pick the language, then produce English text."""
import os
import re
from pathlib import Path

import ctranslate2
import numpy as np
from faster_whisper import WhisperModel

# Windows only finds CUDA libraries installed by pip when they are in PATH.
# Located relative to ctranslate2, so it also works in the .exe.
_nvidia = Path(ctranslate2.__file__).parents[1] / "nvidia"
os.environ["PATH"] = os.pathsep.join([*map(str, _nvidia.glob("*/bin")), os.environ["PATH"]])


def pick_language(probs, main):
    """Chooses only between the main language and English. The main language wins close calls."""
    p_main, p_en = probs.get(main, 0), probs.get("en", 0)
    return "en" if p_en > 1.5 * p_main else main


# Whisper learned from YouTube subtitles, so it makes up these lines on music or noise.
OUTRO = re.compile(r"thank(s| you)( all| so much| very much)? for (your )?(watching|viewing|listening)|see you (next|in the next)|subscribe|subtitles? by", re.I)


def is_made_up(text, no_speech, logprob, compression):
    """Thresholds were chosen from sample clips, see CLAUDE.md."""
    if compression > 2.4:  # one word repeated endlessly
        return True
    if any(c.isalpha() and (ord(c) > 0x24F or c in "ăĂđĐơƠưƯ") for c in text):  # not English
        return True
    if OUTRO.search(text):
        return no_speech > 0.3 or logprob < -0.8
    return no_speech > 0.6 and logprob < -0.7


class Translator:
    @staticmethod
    def check_gpu():
        if not ctranslate2.get_cuda_device_count():
            raise RuntimeError("This app needs an NVIDIA GPU. If this PC has one, update the NVIDIA driver.")

    def __init__(self, model_dir):
        self.check_gpu()
        # Check first, because a wrong path makes faster-whisper download from the internet.
        if not Path(model_dir, "model.bin").is_file():
            raise FileNotFoundError(f"No speech model found in {model_dir}. See docs/MODELS.md.")
        self.model = WhisperModel(str(model_dir), device="cuda", compute_type="int8_float16")
        self(np.zeros(16000, np.float32), "ja")  # the first run is a few seconds slower, so do it at startup

    def __call__(self, audio, main):
        """Returns (language, English text). main: the main language, for example "ja"."""
        _, _, probs = self.model.detect_language(audio)
        lang = pick_language(dict(probs), main)
        segments, _ = self.model.transcribe(
            audio, language=lang, task="transcribe" if lang == "en" else "translate",
            temperature=0,  # by default it retries up to 6 times on unclear audio, which adds a lot of delay
            condition_on_previous_text=False, without_timestamps=True,
            max_new_tokens=100,  # sentences last 8 seconds at most, this stops endless loops
        )
        return lang, " ".join(
            s.text.strip() for s in segments
            if not is_made_up(s.text, s.no_speech_prob, s.avg_logprob, s.compression_ratio)
        )

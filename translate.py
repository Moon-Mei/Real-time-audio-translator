"""Luồng 2: chọn ngôn ngữ rồi ra chữ tiếng Anh."""
import os
import re
from pathlib import Path

import ctranslate2
import numpy as np
from faster_whisper import WhisperModel

# Windows chỉ tìm thấy thư viện CUDA cài bằng pip khi nó nằm trong PATH.
# Tính từ chỗ của ctranslate2 để đúng cả trong bản .exe.
_nvidia = Path(ctranslate2.__file__).parents[1] / "nvidia"
os.environ["PATH"] = os.pathsep.join([*map(str, _nvidia.glob("*/bin")), os.environ["PATH"]])


def pick_language(probs, main):
    """Chỉ chọn giữa ngôn ngữ chính và tiếng Anh. Sát nhau thì chọn ngôn ngữ chính."""
    p_main, p_en = probs.get(main, 0), probs.get("en", 0)
    return "en" if p_en > 1.5 * p_main else main


# Whisper học từ phụ đề YouTube nên hay bịa các câu này khi chỉ có nhạc hoặc tiếng ồn.
OUTRO = re.compile(r"thank(s| you)( all| so much| very much)? for (your )?(watching|viewing|listening)|see you (next|in the next)|subscribe|subtitles? by", re.I)


def is_made_up(text, no_speech, logprob, compression):
    """Các ngưỡng chọn từ clip mẫu, xem CLAUDE.md."""
    if compression > 2.4:  # lặp một từ mãi
        return True
    if any(c.isalpha() and (ord(c) > 0x24F or c in "ăĂđĐơƠưƯ") for c in text):  # không phải tiếng Anh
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
        # Kiểm tra trước, vì đường dẫn sai sẽ khiến faster-whisper tự tải từ mạng.
        if not Path(model_dir, "model.bin").is_file():
            raise FileNotFoundError(f"No speech model found in {model_dir}. See docs/MODELS.md.")
        self.model = WhisperModel(str(model_dir), device="cuda", compute_type="int8_float16")
        self(np.zeros(16000, np.float32), "ja")  # lần chạy đầu chậm hơn vài giây, làm luôn lúc mở

    def __call__(self, audio, main):
        """Trả về (ngôn ngữ, chữ tiếng Anh). main: ngôn ngữ chính, ví dụ "ja"."""
        _, _, probs = self.model.detect_language(audio)
        lang = pick_language(dict(probs), main)
        segments, _ = self.model.transcribe(
            audio, language=lang, task="transcribe" if lang == "en" else "translate",
            temperature=0,  # mặc định thử lại tới 6 lần khi khó nghe, làm trễ tăng vọt
            condition_on_previous_text=False, without_timestamps=True,
            max_new_tokens=100,  # câu dài nhất 8 giây, chặn vòng lặp vô tận
        )
        return lang, " ".join(
            s.text.strip() for s in segments
            if not is_made_up(s.text, s.no_speech_prob, s.avg_logprob, s.compression_ratio)
        )

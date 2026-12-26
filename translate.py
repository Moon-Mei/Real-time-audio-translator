"""Luồng 2: chọn ngôn ngữ rồi ra chữ tiếng Anh."""
import os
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


class Translator:
    def __init__(self, model_dir, main="ja"):
        if not ctranslate2.get_cuda_device_count():
            raise RuntimeError("App cần GPU NVIDIA. Nếu máy có GPU, hãy cập nhật driver NVIDIA.")
        # Kiểm tra trước, vì đường dẫn sai sẽ khiến faster-whisper tự tải từ mạng.
        if not Path(model_dir, "model.bin").is_file():
            raise FileNotFoundError(f"Không thấy model trong {model_dir}, xem MODELS.md")
        self.main = main
        self.model = WhisperModel(str(model_dir), device="cuda", compute_type="int8_float16")
        self(np.zeros(16000, np.float32))  # lần chạy đầu chậm hơn vài giây, làm luôn lúc mở

    def __call__(self, audio):
        """Trả về (ngôn ngữ, chữ tiếng Anh)."""
        _, _, probs = self.model.detect_language(audio)
        lang = pick_language(dict(probs), self.main)
        segments, _ = self.model.transcribe(
            audio, language=lang, task="transcribe" if lang == "en" else "translate",
            temperature=0,  # mặc định thử lại tới 6 lần khi khó nghe, làm trễ tăng vọt
            condition_on_previous_text=False, without_timestamps=True,
        )
        return lang, " ".join(s.text.strip() for s in segments)

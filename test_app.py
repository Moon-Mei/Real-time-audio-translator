"""Chạy: .venv\\Scripts\\python.exe test_app.py (không cần model)"""
import os
import queue
import subprocess
import tempfile
import threading
from pathlib import Path

import numpy as np
from faster_whisper.audio import decode_audio

from audio import CHUNK, RATE, Segmenter, put_latest
from translate import pick_language


def say(text):
    """Giọng đọc có sẵn của Windows, để thử với tiếng nói thật."""
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d, "a.wav")
        subprocess.run(["powershell", "-NoProfile", "-Command",
            "Add-Type -A System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
            f"$s.SetOutputToWaveFile('{wav}'); $s.Speak('{text}'); $s.Dispose()"], check=True)
        return decode_audio(str(wav), sampling_rate=RATE)


def split(audio):
    seg = Segmenter()
    return [s for i in range(0, len(audio), CHUNK) for s in seg.feed(audio[i:i + CHUNK])]


silence = np.zeros(int(1.5 * RATE), np.float32)
assert split(silence) == []
one = say("Hello everyone, welcome to the stream.")
assert len(split(np.concatenate([silence, one, silence, one, silence]))) == 2

long = np.concatenate([say("this is a very long sentence that keeps going and going " * 8), silence])
parts = split(long)
assert len(parts) > 1 and max(map(len, parts)) <= 8.5 * RATE
assert sum(map(len, parts)) > 0.9 * (len(long) - 2 * len(silence))  # không mất lời nói

assert pick_language({"ja": 0.4, "en": 0.5}, "ja") == "ja"  # sát nhau
assert pick_language({"ja": 0.1, "en": 0.8}, "ja") == "en"
assert pick_language({"zh": 0.9, "ja": 0.05}, "ja") == "ja"  # không nhảy sang tiếng khác

q = queue.Queue(maxsize=2)
assert [put_latest(q, i) for i in range(3)] == [False, False, True]
assert [q.get(), q.get()] == [1, 2]

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication

from overlay import Engine, Overlay

app = QApplication([])
engine = Engine("", "ja")
engine.start = lambda: setattr(engine, "stop_flag", threading.Event())  # không mở thiết bị thật
bar = Overlay(engine)
bar.show()
bottom = bar.y() + bar.height()
engine.ready.emit()
assert bar.power.text() == "Tắt"  # nạp xong thì tự bật
for text in ("one", "two", "three " * 60):
    engine.subtitle.emit(text)
app.processEvents()
assert bar.label.text().startswith("two\nthree") and bar.label.height() >= bar.label.heightForWidth(bar.label.width())
assert bar.y() + bar.height() == bottom  # chữ dài thì cao lên trên, không tụt khỏi màn hình
bar.set_locked(True)
assert bar.controls.isHidden() and bar.lock_action.isChecked()
bar.lock_action.setChecked(False)
assert not bar.controls.isHidden()
engine.failed.emit("mất loa")
assert engine.stop_flag is None and "mất loa" in bar.label.text() and bar.power.text() == "Bật"
print("OK")

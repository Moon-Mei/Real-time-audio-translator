"""Run: .venv\\Scripts\\python.exe test_app.py (no model needed)"""
import os
import queue
import subprocess
import tempfile
import threading
from pathlib import Path

import numpy as np
from faster_whisper.audio import decode_audio

from audio import CHUNK, RATE, Resampler, Segmenter, put_latest
from translate import pick_language


def say(text):
    """Windows' built-in voice, to test with real speech."""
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
assert sum(map(len, parts)) > 0.9 * (len(long) - 2 * len(silence))  # no speech lost

assert pick_language({"ja": 0.4, "en": 0.5}, "ja") == "ja"  # close call
assert pick_language({"ja": 0.1, "en": 0.8}, "ja") == "en"
assert pick_language({"zh": 0.9, "ja": 0.05}, "ja") == "ja"  # never jumps to a third language

q = queue.Queue(maxsize=2)
assert [put_latest(q, i) for i in range(3)] == [False, False, True]
assert [q.get(), q.get()] == [1, 2]

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication

from translate import is_made_up

# Real numbers from sample clips
assert is_made_up("Thank you for watching!", 0.738, -0.96, 0.74)
assert is_made_up("Thank you.", 0.833, -0.767, 0.56)
assert is_made_up("Đo Tung Ngọt Nhà Âu", 0.1, -0.3, 0.9)
assert is_made_up("ehhhhhhhhhhhhhhhhhhh", 0.1, -0.2, 9.0)
assert not is_made_up("Pop, pop, pop, pop, pop, pop.", 0.688, -0.395, 1.71)
assert not is_made_up("It's over!", 0.37, -1.087, 0.56)
assert not is_made_up("Thank you for watching!", 0.05, -0.2, 0.74)  # a real goodbye at the end of a stream

import settings
from overlay import Engine, Overlay

app = QApplication([])
engine = Engine("ja")
engine.start = lambda: setattr(engine, "stop_flag", threading.Event())  # do not open a real device
loads = []
engine.load = lambda allow_download=False: loads.append(allow_download)
bar = Overlay(engine, settings.DEFAULTS)
bar.show()
assert not bar.tray.icon().isNull()  # the icon path is right
bottom = bar.y() + bar.height()

bar.on_power()
assert loads == []  # the hotkey does nothing while loading
engine.need_model.emit()
bar.on_power()
bar.on_power()
assert loads == [True]  # downloads only when pressed, and pressing twice does not download twice
engine.failed.emit("no internet")
bar.on_power()
assert loads == [True, True]

engine.ready.emit()
assert bar.power.text() == "Stop"  # starts by itself once loaded
for text in ("one", "two", "three " * 60):
    engine.subtitle.emit(text)
app.processEvents()
assert bar.label.text().startswith("two\nthree") and bar.label.height() >= bar.label.heightForWidth(bar.label.width())
assert bar.y() + bar.height() == bottom  # long text grows upward, not off the screen
assert bar.history.toPlainText().count("\n") == 2
bar.set_locked(True)
assert bar.controls.isHidden() and bar.lock_action.isChecked()
bar.lock_action.setChecked(False)
assert not bar.controls.isHidden()
bar.language.setCurrentText("Korean")
assert engine.lang == "ko"
engine.failed.emit("device lost")
assert engine.stop_flag is None and "device lost" in bar.label.text() and bar.power.text() == "Start"

with tempfile.TemporaryDirectory() as d:
    file = Path(d, "sub", "s.json")
    assert settings.load(file) == settings.DEFAULTS
    settings.save(bar.values(), file)
    assert settings.load(file) == bar.values()
    for bad in ("{", "[]", '{"font_size": "big", "x": 1.5}'):
        file.write_text(bad)
        assert settings.load(file) == settings.DEFAULTS
far = Overlay(engine, {**settings.DEFAULTS, "x": 99999, "bottom": 99999})
assert QApplication.screenAt(far.geometry().center())  # back to the default place when the old screen is gone

for rate in (44100, 48000):
    tone = np.sin(2 * np.pi * 1000 * np.arange(rate) / rate).astype(np.float32)
    resample = Resampler(rate)
    out = np.concatenate([resample(c) for c in np.array_split(tone, 23)])
    assert abs(len(out) - RATE) <= 2 and abs(np.sqrt((out[500:-500] ** 2).mean()) - 0.707) < 0.02

# Resume a partial download, with servers that do and do not support Range
from http.server import BaseHTTPRequestHandler, HTTPServer

import model

data = bytes(range(256)) * 5000
ranges = []


class Files(BaseHTTPRequestHandler):
    def do_GET(self):
        start = int(self.headers["Range"][6:-1])
        ranges.append(start)
        resumable = self.path == "/resume"
        self.send_response(206 if resumable else 200)
        self.end_headers()
        self.wfile.write(data[start:] if resumable else data)

    def log_message(self, *_):
        pass


server = HTTPServer(("127.0.0.1", 0), Files)
threading.Thread(target=server.serve_forever, daemon=True).start()
with tempfile.TemporaryDirectory() as d:
    part = Path(d, "part")
    for path in ("resume", "restart"):
        part.write_bytes(data[:1000])
        model.fetch(f"http://127.0.0.1:{server.server_port}/{path}", part, len(data), lambda _: None)
        assert part.read_bytes() == data
    model.fetch("http://127.0.0.1:1/", part, len(data), lambda _: None)  # already complete, so no network call
assert ranges == [1000, 1000]
server.shutdown()
print("OK")

"""Luồng 1: lấy âm thanh hệ thống và cắt thành từng câu."""
import queue
from contextlib import closing

import av
import numpy as np
import pyaudiowpatch as pyaudio
from faster_whisper.vad import VadOptions, get_speech_timestamps

RATE = 16000
CHUNK = RATE // 5  # kiểm tra hết câu mỗi 0,2 giây

VAD = VadOptions(
    min_silence_duration_ms=500,  # im lặng bao lâu thì coi là hết câu
    max_speech_duration_s=8,  # câu dài hơn thì cắt ở chỗ ngắt hơi gần nhất
    min_speech_duration_ms=250,
    speech_pad_ms=200,
)


class Segmenter:
    """Nhận âm thanh 16 kHz mono từng khúc, trả về các câu đã nói xong."""

    def __init__(self):
        self.buf = np.zeros(0, np.float32)

    def feed(self, chunk):
        self.buf = np.concatenate([self.buf, chunk])
        done = []
        while len(self.buf):
            speech = get_speech_timestamps(self.buf, VAD)
            if not speech:
                self.buf = self.buf[-RATE // 2:]  # giữ lại để không mất đầu câu sau
                break
            start, end = speech[0]["start"], speech[0]["end"]
            if end >= len(self.buf):  # vẫn đang nói
                break
            done.append(self.buf[start:end])
            self.buf = self.buf[end:]
        return done


def system_audio():
    """Sinh ra âm thanh đang phát trên máy, 16 kHz mono."""
    pa = pyaudio.PyAudio()
    # shortcut: chỉ nghe loa mặc định lúc bật, đổi loa/tai nghe thì tắt rồi bật lại
    device = pa.get_default_wasapi_loopback()
    rate, channels = int(device["defaultSampleRate"]), device["maxInputChannels"]
    resampler = av.AudioResampler(format="flt", layout="mono", rate=RATE)
    raw = queue.Queue()

    def on_audio(data, *_):
        raw.put(data)
        return None, pyaudio.paContinue

    stream = pa.open(
        format=pyaudio.paFloat32, channels=channels, rate=rate, input=True,
        input_device_index=device["index"], frames_per_buffer=rate // 20,
        stream_callback=on_audio,
    )
    pending = np.zeros(0, np.float32)
    try:
        while True:
            try:
                data = np.frombuffer(raw.get(timeout=0.3), np.float32)
            except queue.Empty:
                if not stream.is_active():
                    raise RuntimeError("Mất thiết bị âm thanh, hãy bật lại")
                # Windows ngừng gửi dữ liệu khi máy im tiếng. Bù im lặng để câu cuối được chốt.
                yield np.zeros(CHUNK, np.float32)
                continue
            mono = data.reshape(-1, channels).mean(axis=1, dtype=np.float32)
            frame = av.AudioFrame.from_ndarray(mono[None], format="flt", layout="mono")
            frame.rate = rate
            parts = [f.to_ndarray()[0] for f in resampler.resample(frame)]
            pending = np.concatenate([pending, *parts])
            while len(pending) >= CHUNK:
                yield pending[:CHUNK]
                pending = pending[CHUNK:]
    finally:
        stream.close()
        pa.terminate()


def put_latest(q, item):
    """Cho vào hàng đợi, đầy thì bỏ câu cũ nhất. Trả về True nếu đã bỏ một câu."""
    dropped = False
    while True:
        try:
            q.put_nowait(item)
            return dropped
        except queue.Full:
            try:
                q.get_nowait()
                dropped = True
            except queue.Empty:
                pass


def listen(q, stop_flag):
    """Đưa từng câu vào hàng đợi cho đến khi stop_flag bật. Lỗi cũng đi qua hàng đợi."""
    segmenter = Segmenter()
    try:
        with closing(system_audio()) as chunks:
            for chunk in chunks:
                if stop_flag.is_set():
                    return
                for audio in segmenter.feed(chunk):
                    put_latest(q, (stop_flag, audio))
    except Exception as e:
        put_latest(q, e)

"""Thread 1: capture system audio and cut it into sentences."""
import queue
from contextlib import closing

import numpy as np
import pyaudiowpatch as pyaudio
from faster_whisper.vad import VadOptions, get_speech_timestamps

RATE = 16000
CHUNK = RATE // 5  # check for the end of a sentence every 0.2 s

VAD = VadOptions(
    min_silence_duration_ms=500,  # silence that counts as the end of a sentence
    max_speech_duration_s=8,  # longer speech is cut at the nearest pause
    min_speech_duration_ms=250,
    speech_pad_ms=200,
)


class Segmenter:
    """Takes chunks of 16 kHz mono audio, returns the sentences that have ended."""

    def __init__(self):
        self.buf = np.zeros(0, np.float32)

    def feed(self, chunk):
        self.buf = np.concatenate([self.buf, chunk])
        done = []
        while len(self.buf):
            speech = get_speech_timestamps(self.buf, VAD)
            if not speech:
                self.buf = self.buf[-RATE // 2:]  # kept so the start of the next sentence is not lost
                break
            start, end = speech[0]["start"], speech[0]["end"]
            if end >= len(self.buf):  # still speaking
                break
            done.append(self.buf[start:end])
            self.buf = self.buf[end:]
        return done


class Resampler:
    """Converts chunks to 16 kHz. Hand-written because the av library ships x264/x265 (GPL), which cannot be packaged with the app."""

    def __init__(self, rate):
        self.step = rate / RATE
        cutoff = 0.9 * min(1, RATE / rate)  # relative to half the source sample rate
        half = int(16 * max(1, self.step))
        n = np.arange(-half, half + 1)
        taps = cutoff * np.sinc(cutoff * n) * np.hanning(len(n) + 2)[1:-1]
        self.taps = (taps / taps.sum()).astype(np.float32)
        self.buf, self.pos = np.zeros(2 * half, np.float32), 0.0

    def __call__(self, x):
        self.buf = np.concatenate([self.buf, x])
        if len(self.buf) <= len(self.taps):
            return np.zeros(0, np.float32)
        low = np.convolve(self.buf, self.taps, "valid")
        at = np.arange(self.pos, len(low) - 1, self.step)
        out = np.interp(at, np.arange(len(low)), low).astype(np.float32)
        following = at[-1] + self.step if len(at) else self.pos
        used = min(int(following), len(low) - 1)
        self.buf, self.pos = self.buf[used:], following - used
        return out


def system_audio():
    """Yields the audio playing on this PC, 16 kHz mono."""
    pa = pyaudio.PyAudio()
    # shortcut: only hears the default speakers at start, stop and start again after changing device
    device = pa.get_default_wasapi_loopback()
    rate, channels = int(device["defaultSampleRate"]), device["maxInputChannels"]
    resample = Resampler(rate)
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
                    raise RuntimeError("The audio device was disconnected. Press Start to listen again.")
                # Windows sends nothing while the PC is silent. Fill in silence so the last sentence ends.
                yield np.zeros(CHUNK, np.float32)
                continue
            mono = data.reshape(-1, channels).mean(axis=1, dtype=np.float32)
            pending = np.concatenate([pending, resample(mono)])
            while len(pending) >= CHUNK:
                yield pending[:CHUNK]
                pending = pending[CHUNK:]
    finally:
        stream.close()
        pa.terminate()


def put_latest(q, item):
    """Adds to the queue, dropping the oldest sentence when full. Returns True if one was dropped."""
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
    """Queues sentences until stop_flag is set. Errors go through the queue too."""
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

"""Opens the subtitle bar, or measures speed on a video file with --file."""
import argparse
import os
import statistics
import subprocess
import sys
import time
import types

import numpy as np

if getattr(sys, "frozen", False):
    # The .exe ships without av (GPL). faster-whisper only needs it to read files, the app listens to the speakers.
    sys.modules["av"] = types.ModuleType("av")

import model
from audio import CHUNK, RATE, Segmenter
from translate import Translator


def run_file(translate, path, minutes, main_lang):
    from faster_whisper.audio import decode_audio

    audio = decode_audio(path, sampling_rate=RATE)[: int(minutes * 60 * RATE)]
    segmenter, times = Segmenter(), []
    chunks = [audio[i:i + CHUNK] for i in range(0, len(audio), CHUNK)]
    chunks += [np.zeros(CHUNK, np.float32)] * 5  # silence, so the last sentence ends
    for i, chunk in enumerate(chunks):
        for speech in segmenter.feed(chunk):
            start = time.perf_counter()
            lang, text = translate(speech, main_lang)
            times.append(time.perf_counter() - start)
            at = int(i * CHUNK / RATE)
            print(f"{at // 60:02}:{at % 60:02} [{lang} {len(speech) / RATE:.1f}s, translated in {times[-1]:.2f}s] {text}")
    if not times:
        print("No speech found.")
        return
    times.sort()
    print(f"\n{len(times)} sentences, translation: median {statistics.median(times):.2f}s, "
          f"95% under {times[int(len(times) * 0.95)]:.2f}s, longest {times[-1]:.2f}s")
    print("Real delay = the numbers above + about 0.5-0.7s of waiting for the sentence to end.")
    used = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader"],
        capture_output=True, text=True).stdout.strip()
    print(f"VRAM in use on this PC: {used}")


def main():
    if sys.stdout is None:  # the .exe has no terminal, so any library that prints would fail
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", line_buffering=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="model folder, finds large-v3 by default")
    parser.add_argument("--lang", help="main language, for example ja, ko, zh")
    parser.add_argument("--file", help="measure on a video or audio file instead of listening to this PC")
    parser.add_argument("--minutes", type=float, default=5, help="only measure this many minutes from the start of the file")
    args = parser.parse_args()

    if args.file:
        run_file(Translator(args.model or model.find() or "models"), args.file, args.minutes, args.lang or "ja")
    else:
        from overlay import run

        run(args.model, args.lang)


if __name__ == "__main__":
    main()

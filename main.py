"""Mở thanh phụ đề, hoặc đo tốc độ trên file video bằng --file."""
import argparse
import statistics
import subprocess
import sys
import time

import numpy as np

from audio import CHUNK, RATE, Segmenter
from translate import Translator


def run_file(translate, path, minutes):
    from faster_whisper.audio import decode_audio

    audio = decode_audio(path, sampling_rate=RATE)[: int(minutes * 60 * RATE)]
    segmenter, times = Segmenter(), []
    chunks = [audio[i:i + CHUNK] for i in range(0, len(audio), CHUNK)]
    chunks += [np.zeros(CHUNK, np.float32)] * 5  # im lặng để chốt câu cuối
    for i, chunk in enumerate(chunks):
        for speech in segmenter.feed(chunk):
            start = time.perf_counter()
            lang, text = translate(speech)
            times.append(time.perf_counter() - start)
            at = int(i * CHUNK / RATE)
            print(f"{at // 60:02}:{at % 60:02} [{lang} {len(speech) / RATE:.1f}s, dịch {times[-1]:.2f}s] {text}")
    if not times:
        print("Không tìm thấy lời nói.")
        return
    times.sort()
    print(f"\n{len(times)} câu, dịch: giữa {statistics.median(times):.2f}s, "
          f"95% dưới {times[int(len(times) * 0.95)]:.2f}s, lâu nhất {times[-1]:.2f}s")
    print("Độ trễ thật = số trên + khoảng 0,5-0,7s chờ hết câu.")
    used = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader"],
        capture_output=True, text=True).stdout.strip()
    print(f"VRAM cả máy đang dùng: {used}")


def main():
    for stream in (sys.stdout, sys.stderr):
        if stream:  # bản .exe không có terminal
            stream.reconfigure(encoding="utf-8", line_buffering=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="models/faster-whisper-large-v3", help="mặc định: %(default)s")
    parser.add_argument("--lang", default="ja", help="ngôn ngữ chính, mặc định ja")
    parser.add_argument("--file", help="đo trên file video/âm thanh thay vì nghe máy")
    parser.add_argument("--minutes", type=float, default=5, help="chỉ đo bấy nhiêu phút đầu của file")
    args = parser.parse_args()

    if args.file:
        run_file(Translator(args.model, args.lang), args.file, args.minutes)
    else:
        from overlay import run

        run(args.model, args.lang)


if __name__ == "__main__":
    main()

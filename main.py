"""Mở thanh phụ đề, hoặc đo tốc độ trên file video bằng --file."""
import argparse
import os
import statistics
import subprocess
import sys
import time
import types

import numpy as np

if getattr(sys, "frozen", False):
    # Bản .exe không kèm av (GPL). faster-whisper chỉ cần nó để đọc file, app thì nghe loa.
    sys.modules["av"] = types.ModuleType("av")

import model
from audio import CHUNK, RATE, Segmenter
from translate import Translator


def run_file(translate, path, minutes, main_lang):
    from faster_whisper.audio import decode_audio

    audio = decode_audio(path, sampling_rate=RATE)[: int(minutes * 60 * RATE)]
    segmenter, times = Segmenter(), []
    chunks = [audio[i:i + CHUNK] for i in range(0, len(audio), CHUNK)]
    chunks += [np.zeros(CHUNK, np.float32)] * 5  # im lặng để chốt câu cuối
    for i, chunk in enumerate(chunks):
        for speech in segmenter.feed(chunk):
            start = time.perf_counter()
            lang, text = translate(speech, main_lang)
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
    if sys.stdout is None:  # bản .exe không có terminal, thư viện nào in ra sẽ lỗi
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", line_buffering=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="thư mục model, mặc định tự tìm large-v3")
    parser.add_argument("--lang", help="ngôn ngữ chính, ví dụ ja, ko, zh")
    parser.add_argument("--file", help="đo trên file video/âm thanh thay vì nghe máy")
    parser.add_argument("--minutes", type=float, default=5, help="chỉ đo bấy nhiêu phút đầu của file")
    args = parser.parse_args()

    if args.file:
        run_file(Translator(args.model or model.find() or "models"), args.file, args.minutes, args.lang or "ja")
    else:
        from overlay import run

        run(args.model, args.lang)


if __name__ == "__main__":
    main()

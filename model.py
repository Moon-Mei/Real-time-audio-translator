"""Tìm model Whisper trên máy, tải về nếu chưa có."""
import shutil
import threading
from pathlib import Path

from settings import DATA_DIR

NAME = "faster-whisper-large-v3"
REVISION = "edaa852ec7e145841d8ffdb056a99866b5f0a478"  # ghim bản đã thử
FILES = ["config.json", "model.bin", "preprocessor_config.json", "tokenizer.json", "vocabulary.json"]
SIZE = 3_090_838_000


def find():
    """Ưu tiên thư mục models cạnh code, rồi tới thư mục dữ liệu của app. Không có thì trả về None."""
    for folder in (Path(__file__).parent / "models" / NAME, DATA_DIR / "models" / NAME):
        if all((folder / f).is_file() for f in FILES):
            return folder


def download(on_percent):
    """Tải model, gọi on_percent(0-100) mỗi giây. Tải dở thì lần sau tải tiếp."""
    from huggingface_hub import snapshot_download

    folder = DATA_DIR / "models" / NAME
    folder.mkdir(parents=True, exist_ok=True)
    have = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
    if shutil.disk_usage(folder).free < SIZE - have + 500_000_000:
        raise OSError("Not enough disk space. The speech model needs 3.6 GB free.")
    done = threading.Event()

    def report():
        while not done.wait(1):
            size = 0
            for f in folder.rglob("*"):
                try:
                    size += f.stat().st_size
                except OSError:
                    pass  # file tạm vừa được đổi tên
            on_percent(min(99, size * 100 // SIZE))

    threading.Thread(target=report, daemon=True).start()
    try:
        snapshot_download(f"Systran/{NAME}", revision=REVISION, local_dir=folder, allow_patterns=FILES)
    finally:
        done.set()
    return folder

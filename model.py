"""Finds the Whisper model on this PC, or downloads it."""
import hashlib
import shutil
import urllib.request
from pathlib import Path

from settings import DATA_DIR

NAME = "faster-whisper-large-v3"
# Pinned to the version that was tested.
URL = f"https://huggingface.co/Systran/{NAME}/resolve/edaa852ec7e145841d8ffdb056a99866b5f0a478/"
SHA256 = "69f74147e3334731bc3a76048724833325d2ec74642fb52620eda87352e3d4f1"
SIZE = 3_087_284_237
SMALL_FILES = ["config.json", "preprocessor_config.json", "tokenizer.json", "vocabulary.json"]


def find():
    """Looks in the models folder next to the code, then in the app data folder. Returns None if missing."""
    for folder in (Path(__file__).parent / "models" / NAME, DATA_DIR / "models" / NAME):
        if all((folder / f).is_file() for f in ["model.bin", *SMALL_FILES]):
            return folder


def fetch(url, part, size, on_percent):
    """Downloads into part, continuing what is already there. huggingface_hub starts over when the app is killed."""
    have = part.stat().st_size if part.exists() else 0
    if have >= size:
        return
    request = urllib.request.Request(url, headers={"Range": f"bytes={have}-"})
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status != 206:  # the server cannot resume
            have = 0
        with open(part, "ab" if have else "wb") as f:
            while block := response.read(1 << 20):
                f.write(block)
                have += len(block)
                on_percent(min(99, have * 100 // size))


def download(on_percent):
    folder = DATA_DIR / "models" / NAME
    folder.mkdir(parents=True, exist_ok=True)
    for name in SMALL_FILES:
        with urllib.request.urlopen(URL + name, timeout=30) as response:
            (folder / name).write_bytes(response.read())
    if not (folder / "model.bin").is_file():
        part = folder / "model.bin.part"
        have = part.stat().st_size if part.exists() else 0
        if shutil.disk_usage(folder).free < SIZE - have + 500_000_000:
            raise OSError("Not enough disk space. The speech model needs 3.6 GB free.")
        fetch(URL + "model.bin", part, SIZE, on_percent)
        if part.stat().st_size < SIZE:
            raise OSError("The download stopped early. Press Retry to continue it.")
        with open(part, "rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
                part.unlink()
                raise OSError("The downloaded model is damaged. Press Retry to download it again.")
        part.rename(folder / "model.bin")
    return folder

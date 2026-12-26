"""The app data folder, and the settings kept between launches."""
import json
import os
from pathlib import Path

DATA_DIR = Path(os.environ["LOCALAPPDATA"], "RealTimeAudioTranslator")
FILE = DATA_DIR / "settings.json"
DEFAULTS = {"font_size": 24, "opacity": 60, "lang": "ja", "x": None, "bottom": None}


def load(file=FILE):
    """Uses the defaults when the file is missing, broken or has wrong types."""
    try:
        saved = json.loads(file.read_text("utf-8"))
        saved = saved if isinstance(saved, dict) else {}
    except (OSError, ValueError):
        saved = {}
    return {
        key: saved[key] if type(saved.get(key)) is (type(default) if default is not None else int) else default
        for key, default in DEFAULTS.items()
    }


def save(values, file=FILE):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(values), "utf-8")

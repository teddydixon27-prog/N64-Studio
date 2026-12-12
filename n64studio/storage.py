import json
import os
from pathlib import Path

APP_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "N64Studio"
DATA_FILE = APP_DIR / "library.json"


def load_data():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    default = {"roms": [], "emulator": "", "fullscreen": False, "extra_args": ""}
    if not DATA_FILE.exists():
        return default
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return default
        for key, value in default.items():
            data.setdefault(key, value)
        return data
    except (OSError, ValueError, TypeError):
        return default


def save_data(data):
    APP_DIR.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

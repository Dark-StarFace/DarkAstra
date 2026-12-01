"""Local settings JSON under %LOCALAPPDATA%\\DarkAstra."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from app.themes import DEFAULT_THEME, THEME_IDS

APP_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DarkAstra"
SETTINGS_PATH = APP_DIR / "settings.json"
DB_PATH = APP_DIR / "ledger.db"

_DEFAULTS: dict[str, Any] = {
    "theme": DEFAULT_THEME,
    "last_wallet": "GoPay",
    "check_updates": True,
    "github_repo": "Dark-StarFace/DarkAstra",  # override di settings.json jika fork
}


def ensure_app_dir() -> Path:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    return APP_DIR


def load_settings() -> dict[str, Any]:
    ensure_app_dir()
    data = dict(_DEFAULTS)
    if SETTINGS_PATH.exists():
        try:
            raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                data.update(raw)
        except (OSError, json.JSONDecodeError):
            pass
    if data.get("theme") not in THEME_IDS:
        data["theme"] = DEFAULT_THEME
    return data


def save_settings(data: dict[str, Any]) -> None:
    ensure_app_dir()
    merged = load_settings()
    merged.update(data)
    SETTINGS_PATH.write_text(
        json.dumps(merged, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

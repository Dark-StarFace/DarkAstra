"""Backup / restore DarkAstra data (DB + settings) as a zip file."""

from __future__ import annotations

import json
import shutil
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.settings_store import APP_DIR, DB_PATH, SETTINGS_PATH, ensure_app_dir

BACKUP_META = "darkastra_backup.json"
INCLUDE_NAMES = ("ledger.db", "settings.json")


def default_backup_name() -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    return f"DarkAstra-backup-{stamp}.zip"


def create_backup(dest: Path) -> Path:
    """Write zip containing ledger.db + settings.json (+ meta)."""
    ensure_app_dir()
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)

    meta = {
        "app": "DarkAstra",
        "format": 1,
        "created_at": datetime.now().replace(microsecond=0).isoformat(sep=" "),
        "files": [],
    }

    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in INCLUDE_NAMES:
            src = APP_DIR / name
            if src.exists():
                zf.write(src, arcname=name)
                meta["files"].append(name)
        zf.writestr(
            BACKUP_META,
            json.dumps(meta, ensure_ascii=False, indent=2),
        )
    return dest


def inspect_backup(zip_path: Path) -> dict:
    zip_path = Path(zip_path)
    info = {"ok": False, "files": [], "created_at": "", "error": ""}
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = set(zf.namelist())
            info["files"] = sorted(n for n in names if n in INCLUDE_NAMES)
            if BACKUP_META in names:
                meta = json.loads(zf.read(BACKUP_META).decode("utf-8"))
                info["created_at"] = str(meta.get("created_at") or "")
            if "ledger.db" not in names:
                info["error"] = "Zip bukan backup DarkAstra (ledger.db tidak ada)."
                return info
            info["ok"] = True
    except Exception as e:  # noqa: BLE001
        info["error"] = str(e)
    return info


def restore_backup(zip_path: Path, *, keep_pre_restore: bool = True) -> Path:
    """
    Replace local data from backup zip.
    Optionally keeps a safety copy under %LOCALAPPDATA%\\DarkAstra\\pre_restore_*.
    Returns path to safety folder (or APP_DIR if none).
    """
    zip_path = Path(zip_path)
    info = inspect_backup(zip_path)
    if not info["ok"]:
        raise ValueError(info["error"] or "Backup tidak valid")

    ensure_app_dir()
    safety: Optional[Path] = None
    if keep_pre_restore:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        safety = APP_DIR / f"pre_restore_{stamp}"
        safety.mkdir(parents=True, exist_ok=True)
        for name in INCLUDE_NAMES:
            src = APP_DIR / name
            if src.exists():
                shutil.copy2(src, safety / name)

    with zipfile.ZipFile(zip_path, "r") as zf, tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        zf.extractall(tmp_path)
        for name in INCLUDE_NAMES:
            extracted = tmp_path / name
            if extracted.exists():
                shutil.copy2(extracted, APP_DIR / name)

    return safety or APP_DIR

"""DarkAstra — buku kas semi-otomatis."""

from pathlib import Path

def _read_version() -> str:
    for base in (Path(__file__).resolve().parent.parent, Path.cwd()):
        vf = base / "VERSION"
        if vf.exists():
            return vf.read_text(encoding="utf-8").strip() or "0.1.1"
    return "0.1.1"

__version__ = _read_version()

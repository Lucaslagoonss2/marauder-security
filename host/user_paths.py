"""User-writable paths for MARAUDER host tools."""
from __future__ import annotations
import os
import sys
from pathlib import Path

def _xdg_path(variable: str, fallback: Path) -> Path:
    value = os.environ.get(variable)
    if not value:
        return fallback
    candidate = Path(value).expanduser()
    # XDG base directories must be absolute; ignore malformed relative values.
    return candidate if candidate.is_absolute() else fallback

def state_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")).expanduser()
        return base / "Marauder Security" / "State"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / "marauder-security"
    base = _xdg_path("XDG_STATE_HOME", Path.home() / ".local" / "state")
    return base / "marauder-security"

def data_dir() -> Path:
    configured = os.environ.get("MARAUDER_DATA_DIR")
    if configured:
        return Path(configured).expanduser()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")).expanduser()
        return base / "Marauder Security" / "Data"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "marauder-security"
    base = _xdg_path("XDG_DATA_HOME", Path.home() / ".local" / "share")
    return base / "marauder-security"

def log_dir() -> Path:
    return state_dir() / "logs"

def export_dir() -> Path:
    return data_dir() / "exports"

def evidence_dir() -> Path:
    return data_dir() / "evidence"

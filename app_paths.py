"""Shared per-user data paths for ConfigKit Recovery."""
from __future__ import annotations

import os
from pathlib import Path


def user_data_dir() -> Path:
    """Return a writable, per-user folder outside the installed application."""
    base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    folder = base / "ConfigKit" / "Recovery"
    folder.mkdir(parents=True, exist_ok=True)
    return folder

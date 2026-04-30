"""Application root and writable data directory (next to the .exe when built with PyInstaller)."""
from __future__ import annotations

import sys
from pathlib import Path


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def app_data_dir() -> Path:
    return app_root() / "data"


def logo_image_paths() -> list[Path]:
    """Bundled logo paths (first existing file wins)."""
    root = app_root()
    return [
        root / "assets" / "luwang_logo.jpeg",
        root / "WhatsApp Image 2025-09-20 at 3.02.35 PM.jpeg",
    ]

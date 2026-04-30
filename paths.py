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
    """Bundled logo paths (first existing file wins).

    When frozen, check next to the exe, then PyInstaller's extract dir / _internal
    (layout differs between one-file and one-folder builds).
    """
    roots: list[Path] = []
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        roots.append(exe_dir)
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            roots.append(Path(meipass))
        internal = exe_dir / "_internal"
        if internal.is_dir():
            roots.append(internal)
    else:
        roots.append(Path(__file__).resolve().parent)

    rels = [
        Path("assets") / "luwang_logo.jpeg",
        Path("WhatsApp Image 2025-09-20 at 3.02.35 PM.jpeg"),
    ]
    out: list[Path] = []
    seen: set[str] = set()
    for root in roots:
        for rel in rels:
            p = (root / rel).resolve()
            key = str(p)
            if key not in seen:
                seen.add(key)
                out.append(p)
    return out

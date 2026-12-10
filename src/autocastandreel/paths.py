"""Where AutoCastAndReel keeps its files.

Set AUTOCASTANDREEL_HOME to put everything under one directory (used by tests and CI).
Otherwise follow the OS convention via platformdirs.
"""

from __future__ import annotations

import contextlib
import os
import shutil
from pathlib import Path

import platformdirs

APP_NAME = "AutoCastAndReel"
OLD_APP_NAME = "wowfish"  # the name before the rename; its config is copied over once


def _home() -> Path | None:
    raw = os.environ.get("AUTOCASTANDREEL_HOME")
    return Path(raw).expanduser() if raw else None


def _ensure(p: Path) -> Path:
    p.mkdir(parents=True, exist_ok=True)
    return p


def _migrate_old_config(new_dir: Path) -> None:
    """Copy config.toml from the pre-rename folder, once, if the new folder has none yet."""
    new_file = new_dir / "config.toml"
    old_file = Path(platformdirs.user_config_dir(OLD_APP_NAME)) / "config.toml"
    if new_file.exists() or not old_file.is_file():
        return
    with contextlib.suppress(OSError):  # start with a fresh config rather than fail to start
        shutil.copy2(old_file, new_file)


def config_dir() -> Path:
    home = _home()
    if home:
        return _ensure(home / "config")
    d = _ensure(Path(platformdirs.user_config_dir(APP_NAME)))
    _migrate_old_config(d)
    return d


def cache_dir() -> Path:
    home = _home()
    return _ensure(home / "cache" if home else Path(platformdirs.user_cache_dir(APP_NAME)))


def log_dir() -> Path:
    home = _home()
    return _ensure(home / "log" if home else Path(platformdirs.user_log_dir(APP_NAME)))


def config_file() -> Path:
    return config_dir() / "config.toml"


def log_file() -> Path:
    return log_dir() / "AutoCastAndReel.log"

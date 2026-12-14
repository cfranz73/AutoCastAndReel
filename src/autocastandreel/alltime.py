"""All Time Fishing Stats: casts, catches, misses, bites and time, added up over every session
and kept between runs in alltime_stats.json next to config.toml. No Tk here."""

from __future__ import annotations

import contextlib
import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from autocastandreel import paths
from autocastandreel.engine.events import Stats

FILE_NAME = "alltime_stats.json"


@dataclass(frozen=True)
class Totals:
    casts: int = 0
    catches: int = 0
    misses: int = 0
    bites: int = 0
    seconds: float = 0.0

    @classmethod
    def of(cls, stats: Stats) -> Totals:
        return cls(stats.casts, stats.catches, stats.misses, stats.bites_heard, stats.elapsed_s)

    def __add__(self, other: Totals) -> Totals:
        return Totals(*(getattr(self, f.name) + getattr(other, f.name) for f in fields(self)))

    def __sub__(self, other: Totals) -> Totals:
        return Totals(*(getattr(self, f.name) - getattr(other, f.name) for f in fields(self)))

    def time_text(self) -> str:
        """H:MM:SS; the hours keep counting past 24."""
        m, s = divmod(int(self.seconds), 60)
        h, m = divmod(m, 60)
        return f"{h}:{m:02d}:{s:02d}"


def stats_file() -> Path:
    return paths.config_dir() / FILE_NAME


def load() -> Totals:
    """The saved totals; zeros when there is no file yet or it cannot be read."""
    try:
        raw = json.loads(stats_file().read_text(encoding="utf-8"))
        return Totals(
            casts=max(0, int(raw.get("casts", 0))),
            catches=max(0, int(raw.get("catches", 0))),
            misses=max(0, int(raw.get("misses", 0))),
            bites=max(0, int(raw.get("bites", 0))),
            seconds=max(0.0, float(raw.get("seconds", 0.0))),
        )
    except (OSError, ValueError, TypeError, AttributeError):
        return Totals()


def save(totals: Totals) -> None:
    """Write the totals; a failed write is skipped rather than stopping the bot."""
    target = stats_file()
    tmp = target.with_suffix(".tmp")
    with contextlib.suppress(OSError):
        tmp.write_text(json.dumps(asdict(totals), indent=2), encoding="utf-8")
        tmp.replace(target)  # all or nothing: a crash mid-write never leaves half a file

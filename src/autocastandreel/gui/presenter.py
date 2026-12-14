"""Turns engine events into the words the console prints and the GUI shows, and owns the
engine thread. No Tk here."""

from __future__ import annotations

import queue
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from loguru import logger

from autocastandreel import alltime
from autocastandreel.audio import AudioUnavailable
from autocastandreel.config import (
    PREVIEW_QUALITIES,
    Config,
    PreviewQuality,
    format_bdz,
    load_config,
    parse_bdz,
    save_config,
)
from autocastandreel.engine import events as ev
from autocastandreel.engine.state import State
from autocastandreel.engine.thread import EngineThread
from autocastandreel.input import keys
from autocastandreel.vision.region import FULL, Region


def describe(event: ev.Event) -> str:
    """One line per event; the console and the GUI say the same thing."""
    match event:
        case ev.StateChanged(did=did, next=nxt):
            return f"{did}. {nxt}."
        case ev.IconFound(score=score, where=(x, y)):
            return f"Gear icon detected at ({x}, {y}), score {score:.2f}"
        case ev.Calibrated(size=size, score=score):
            return f"Measured the gear icon at {size} px (score {score:.2f})"
        case ev.IconLost():
            return "Lost sight of the gear icon"
        case ev.BiteHeard(clip=clip, score=score):
            return f"Heard the splash ({score:.2f}, {clip})"
        case ev.KeyPressed(key=key, why="cast"):
            return f"Pressed {key} to cast"
        case ev.KeyPressed(key=key, why="jump"):
            return f"Pressed {key} to jump"
        case ev.KeyPressed(key=key, why="quit"):
            return f"Pressed {key} to quit the game"
        case ev.KeyPressed(key=key, why="lure"):
            return f"Pressed {key} to put the lure on"
        case ev.KeyPressed(key=key):
            return f"Pressed {key} to interact"
        case ev.Caught():
            return "Caught something; the bobber is gone"
        case ev.LootError(in_a_row=n):
            return f"A red error line came up after the catch ({n} in a row); bags full?"
        case ev.Timeout(what="icon", after_s=s, detail=detail) if detail:
            return f"No gear icon within {s:g} s: {detail}; recasting"
        case ev.Timeout(what="icon", after_s=s):
            return f"No gear icon within {s:g} s; recasting"
        case ev.Timeout(what="bite", after_s=s, detail=detail) if detail:
            return f"No splash within {s:g} s; {detail}; recasting"
        case ev.Timeout(what="bite", after_s=s):
            return f"No splash within {s:g} s; recasting"
        case ev.Listening(best_clip=clip, best_score=score, threshold=threshold):
            which = f" ({clip})" if clip else ""  # no clip: everything so far was silence
            return f"Best match so far {max(score, 0.0):.2f}{which}; threshold {threshold:.2f}"
        case ev.Timeout(after_s=s):
            return f"Bobber still there {s:g} s after Interact; recasting"
        case ev.Paused(reason=reason):
            return f"Paused: {reason}"
        case ev.Resumed():
            return "Resumed"
        case ev.Stats():
            return event.as_line()
        case ev.Error(message=message):
            return f"Error: {message}"
        case ev.Stopped(reason=reason):
            return f"Stopped ({reason})"
    return type(event).__name__


@dataclass
class ScoreTrace:
    """One cast's per-clip scores for the Scores graph, from the bobber found to bite/timeout."""

    t0: float = 0.0  # engine time the bobber was found; the graph's x is t - t0
    points: list[tuple[float, dict[str, float]]] = field(default_factory=list)  # (t, peaks)
    threshold: float | None = None  # what the running detector compares against
    bite: tuple[float, str, float] | None = None  # (t, clip, score) when the bot heard it
    timed_out: bool = False
    version: int = 0  # bumped on every change, so the graph redraws only when needed


@dataclass
class View:
    state: str
    did: str
    next: str
    stats: str
    alltime: alltime.Totals  # All Time Fishing Stats, this session included
    preview: ev.Preview | None  # the newest live picture; None before the first
    running: bool
    new_lines: list[str] = field(default_factory=list)
    trace: ScoreTrace = field(default_factory=ScoreTrace)


class Presenter:
    def __init__(
        self,
        *,
        build_engine: Callable[..., Any] | None = None,
    ) -> None:
        from autocastandreel.audio.devices import audio_follows_window
        from autocastandreel.engine.engine import build_engine as real_build

        self._build_engine = build_engine or real_build
        self.audio_follows_window: bool = audio_follows_window()

        self.cfg: Config = load_config()[0]
        self._failures: queue.Queue[str] = queue.Queue()  # what Start could not do
        self._thread: EngineThread | None = None
        self.state = State.IDLE.name
        self.did = "Not started"
        self.next = "Press Start when the game is at the water"
        self.stats = ev.Stats(0.0).as_line()
        # All Time Fishing Stats: the saved totals, kept up to date with each Stats event of the
        # running session. `_counted` is the part of this session already added to them.
        self.alltime: alltime.Totals = alltime.load()
        self._counted = alltime.Totals()
        self.preview: ev.Preview | None = None
        self._before_pause: tuple[str, str, str] | None = None
        self.trace = ScoreTrace()
        # The zone the user set (the whole window until dragged), or the remembered BDZ. Every
        # Start begins from it: the bot snaps it to the first gear and grows it toward gears
        # found outside it. With remember_bdz on, what it learned is kept for the next session.
        self.limit: Region = (
            parse_bdz(self.cfg.vision.bdz) if self.cfg.vision.remember_bdz else FULL
        )
        self.zone: Region = self.limit  # where the bot looks now: dragged, or as it learns

    # -- config -----------------------------------------------------------------------------

    def reload(self) -> None:
        self.cfg = load_config()[0]

    def save_keys(
        self, cast_key: str, interact_key: str, quit_key: str = "", lure_key: str = ""
    ) -> None:
        cast, interact = keys.normalize_key(cast_key), keys.normalize_key(interact_key)
        quit_, lure = keys.normalize_key(quit_key), keys.normalize_key(lure_key)  # "" = none
        for name in (cast, interact, *(k for k in (quit_, lure) if k)):
            if not keys.is_supported_key(name):
                raise ValueError(f"unsupported key {name!r}: use a letter, digit, F1-F12, or space")
        self.reload()
        game = replace(
            self.cfg.game, cast_key=cast, interact_key=interact, quit_key=quit_, lure_key=lure
        )
        save_config(replace(self.cfg, game=game))
        self.reload()

    def save_session_minutes(self, minutes: int) -> None:
        if minutes < 0:
            raise ValueError("the time limit must be 0 (forever) or more minutes")
        self.reload()
        if minutes != self.cfg.game.session_minutes:  # saving rewrites the file; skip if unchanged
            save_config(replace(self.cfg, game=replace(self.cfg.game, session_minutes=minutes)))
            self.reload()

    def save_remember_bdz(self, on: bool) -> None:
        """Remember the BDZ between sessions, starting with the one shown now; or forget it."""
        self.reload()
        bdz = format_bdz(self.zone) if on else ""
        vision = replace(self.cfg.vision, remember_bdz=on, bdz=bdz)
        if vision != self.cfg.vision:
            save_config(replace(self.cfg, vision=vision))
            self.reload()

    def _remember_zone(self) -> None:
        """A session ended: keep its BDZ for the next one, in this run and the next launch."""
        self.limit = self.zone
        self.reload()
        if self.cfg.vision.remember_bdz and self.cfg.vision.bdz != format_bdz(self.zone):
            save_config(
                replace(self.cfg, vision=replace(self.cfg.vision, bdz=format_bdz(self.zone)))
            )
            self.reload()

    @property
    def preview_quality(self) -> PreviewQuality:
        """How the Fish tab's live picture is made, from the Setup tab's choice."""
        return PREVIEW_QUALITIES[self.cfg.vision.preview_quality]

    def save_preview_quality(self, name: str) -> None:
        """Save the live picture's quality ("low", "better", "best"); a running bot switches to
        it at once."""
        if name not in PREVIEW_QUALITIES:
            raise ValueError(f"unknown preview quality {name!r}")
        self.reload()
        if name != self.cfg.vision.preview_quality:
            save_config(replace(self.cfg, vision=replace(self.cfg.vision, preview_quality=name)))
            self.reload()
        if self._thread is not None:
            engine, q = self._thread.engine, self.preview_quality
            engine.preview_s, engine.preview_width = q.interval_s, q.width

    def save_stop_when_bags_full(self, on: bool) -> None:
        """Whether the bot stops once the bags are full; used from the next Start."""
        self.reload()
        if on != self.cfg.run.stop_when_bags_full:
            save_config(replace(self.cfg, run=replace(self.cfg.run, stop_when_bags_full=on)))
            self.reload()

    def save_background(self, on: bool) -> None:
        """Whether the bot fishes while another window has focus; used from the next Start."""
        self.reload()
        if on != self.cfg.run.background:
            save_config(replace(self.cfg, run=replace(self.cfg.run, background=on)))
            self.reload()

    def audio_devices(self) -> list[Any]:
        """macOS cannot capture one app, so there it is the input devices, BlackHole first
        (default). Elsewhere the bot hears the picked window's app and there is nothing to choose.
        """
        from autocastandreel.audio.devices import list_loopback_devices

        if self.audio_follows_window:
            return []
        try:
            return list_loopback_devices()
        except AudioUnavailable:
            return []

    def default_device(self) -> Any | None:
        """The device to preselect: a virtual one, or none at all. Never the microphone."""
        return next((d for d in self.audio_devices() if d.is_default), None)

    def save_audio_device(self, device: str) -> None:
        """macOS: the input device the game's sound is routed into ("" = BlackHole or the like)."""
        save_config(replace(self.cfg, audio=replace(self.cfg.audio, device=device)))
        self.reload()

    def save_bite_threshold(self, value: str) -> float:
        """Check and save the bite threshold typed on the Setup tab; the bot uses it from the
        next Start. Raises ValueError with a plain message when it is not a number in (0, 1]."""
        try:
            threshold = float(value)
        except ValueError:
            raise ValueError(f"{value.strip() or 'empty'} is not a number") from None
        if not 0.0 < threshold <= 1.0:
            raise ValueError("must be more than 0 and at most 1")
        self.reload()
        save_config(replace(self.cfg, audio=replace(self.cfg.audio, bite_threshold=threshold)))
        self.reload()
        return threshold

    def prerequisites(self, request: bool = False) -> list[str]:
        """What blocks Start before a window is picked, in plain words; empty when the bot can
        run. Start passes `request`; the check when the window opens does not."""
        from autocastandreel.audio.devices import mac_device_name
        from autocastandreel.engine.engine import preflight_problems

        reasons = preflight_problems(request)
        if not self.audio_follows_window:
            try:
                mac_device_name(self.cfg.audio.device)
            except AudioUnavailable as e:
                reasons.append(str(e))
        return reasons

    # -- the bot ----------------------------------------------------------------------------

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, window: Any, lure_left_min: float = 0.0) -> None:
        """Start fishing in `window`. `lure_left_min`: minutes left on a lure already on the
        pole, so the bot does not put another one over it before it runs out."""
        if self.running:
            return
        self.reload()
        try:
            engine = self._build_engine(
                self.cfg, window, preview_s=self.preview_quality.interval_s,
                preview_width=self.preview_quality.width, zone=self.limit,
                lure_left_s=max(0.0, lure_left_min) * 60,
            )  # fmt: skip
        except Exception as e:
            self._failures.put(f"Cannot start: {e}")
            return
        self._thread = EngineThread(engine)
        self._counted = alltime.Totals()  # a new session: nothing of it counted yet
        self._thread.start()
        self.zone = self.limit  # a new session learns the zone from scratch
        self.state = State.IDLE.name
        self.did = "Started"
        self.next = "Casting"

    def stop(self) -> None:
        if self._thread is not None:
            self._thread.stop()

    def set_zone(self, zone: Region) -> None:
        """Look for the gear only inside `zone`; a running bot uses it from its next look."""
        self.limit = self.zone = zone
        if self._thread is not None:
            self._thread.engine.set_zone(zone)

    def reset_alltime(self) -> None:
        """Set the All Time Fishing Stats to zero. A running session counts on from here."""
        self.alltime = alltime.Totals()
        alltime.save(self.alltime)

    def _count(self, stats: ev.Stats) -> None:
        """Add what the session did since the last count to the all-time totals, and save."""
        now = alltime.Totals.of(stats)
        if now != self._counted:
            self.alltime = self.alltime + (now - self._counted)
            self._counted = now
            alltime.save(self.alltime)

    def shutdown(self) -> None:
        if self._thread is not None:
            self._thread.stop(timeout=3.0)
            stats = getattr(self._thread.engine, "stats", None)  # the window is closing: no
            if isinstance(stats, ev.Stats):  # more polls, so count the session's end here
                self._count(stats)
            self._thread = None

    def poll(self) -> View:
        lines: list[str] = []
        if self._thread is not None:
            q = self._thread.events
            while True:
                try:
                    event = q.get_nowait()
                except queue.Empty:
                    break
                if isinstance(event, ev.Scores):  # the graph's feed: not a log line
                    self._add_scores(event)
                    continue
                lines.append(describe(event))
                logger.debug(lines[-1])
                self._apply(event)
            newest = getattr(self._thread.engine, "preview", None)  # the live picture's slot
            if newest is not None:
                self.preview = newest
            self.zone = getattr(self._thread.engine, "zone", self.zone)  # it learns the zone
            if not self._thread.is_alive() and q.empty():
                self._thread = None
                if self.cfg.vision.remember_bdz:
                    self._remember_zone()
        if self.preview is not None and self.preview.scan is not None and not self.running:
            self.preview = replace(self.preview, scan=None)  # stopped mid-scan: no bar left up
        while True:
            try:
                lines.append(self._failures.get_nowait())
            except queue.Empty:
                break
        return View(
            self.state, self.did, self.next, self.stats, self.alltime, self.preview,
            self.running, lines, self.trace,
        )  # fmt: skip

    def _add_scores(self, event: ev.Scores) -> None:
        self.trace.points.append((event.t, event.peaks))
        self.trace.threshold = event.threshold
        self.trace.version += 1

    def _apply(self, event: ev.Event) -> None:
        match event:
            case ev.StateChanged(state=state, did=did, next=nxt):
                self.state, self.did, self.next = state.name, did, nxt
            case ev.IconFound():
                self.trace = ScoreTrace(
                    t0=event.t, threshold=self.trace.threshold, version=self.trace.version + 1
                )
            case ev.BiteHeard(clip=clip, score=score):
                self.trace.bite = (event.t, clip, score)
                self.trace.version += 1
            case ev.Timeout(what="bite"):
                self.trace.timed_out = True
                self.trace.version += 1
            case ev.Stats():
                self.stats = event.as_line()
                self._count(event)
            case ev.Paused(reason=reason):
                self._before_pause = (self.state, self.did, self.next)
                self.state, self.did, self.next = State.PAUSED.name, f"Paused: {reason}", "Waiting"
            case ev.Resumed(state=state):
                if self._before_pause is not None and self._before_pause[0] == state.name:
                    self.state, self.did, self.next = self._before_pause
                else:
                    self.state, self.did, self.next = state.name, "Resumed", "Carrying on"
                self._before_pause = None
            case ev.Stopped(reason=reason):
                self.state, self.did, self.next = State.STOPPED.name, f"Stopped ({reason})", "Idle"
            case ev.Error(message=message):
                self.did = f"Error: {message}"

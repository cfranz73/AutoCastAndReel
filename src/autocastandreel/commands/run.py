"""`AutoCastAndReel run`: fish until Ctrl-C or the session limit, printing every event."""

from __future__ import annotations

import queue
import time

import typer
from loguru import logger

from autocastandreel.audio import AudioUnavailable
from autocastandreel.commands._common import (
    fail,
    load_config_or_fail,
    pick_window_or_fail,
    preflight_or_fail,
)
from autocastandreel.engine import events as ev
from autocastandreel.engine.engine import build_engine
from autocastandreel.engine.thread import EngineThread
from autocastandreel.errors import NotSupported
from autocastandreel.gui.presenter import describe


def _line(event: ev.Event) -> str:
    text = describe(event)
    logger.debug(text)  # the log file keeps the session; the terminal shows it below
    return f"{time.strftime('%H:%M:%S')}  {text}"


def run(
    minutes: float | None = typer.Option(
        None, "--minutes", min=0.0, help="Stop after this long (default: game.session_minutes)."
    ),
    lure_left: float = typer.Option(
        0.0,
        "--lure-left",
        min=0.0,
        help="Minutes left on a lure already on the pole; no lure is put on until it runs out.",
    ),
) -> None:
    """Cast, find the bobber, hear the splash, press Interact, loot, repeat. Ctrl-C stops."""
    cfg = load_config_or_fail()
    preflight_or_fail()
    window = pick_window_or_fail()
    try:
        engine = build_engine(
            cfg,
            window,
            session_s=None if minutes is None else minutes * 60,
            lure_left_s=lure_left * 60,
        )
    except (RuntimeError, NotSupported, AudioUnavailable) as e:
        fail(str(e))
    thread = EngineThread(engine)
    thread.start()
    w = engine.window
    typer.echo(f"fishing in {w.title!r} ({w.width}x{w.height}); Ctrl-C stops", err=True)
    audio_name = getattr(engine.audio, "name", type(engine.audio).__name__)
    logger.debug(f"run: window {w.width}x{w.height}, audio {audio_name}")
    try:
        while True:
            try:
                event = engine.events.get(timeout=0.2)
            except queue.Empty:
                if not thread.is_alive():
                    break
                continue
            if not isinstance(event, ev.Scores):  # the GUI's graph feed, 10 a second
                typer.echo(_line(event))
            if isinstance(event, ev.Stopped):
                break
    except KeyboardInterrupt:
        typer.echo("stopping", err=True)
        thread.stop()
        while not engine.events.empty():
            event = engine.events.get_nowait()
            if not isinstance(event, ev.Scores):
                typer.echo(_line(event))
    # The engine thread is a daemon: let it close the audio before exiting.
    thread.stop(timeout=10.0)
    typer.echo(engine.stats.as_line())


def register(app: typer.Typer) -> None:
    app.command("run")(run)

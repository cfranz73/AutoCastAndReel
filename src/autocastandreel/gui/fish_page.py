"""Fish tab: Start/Stop with the cast, catch, miss and bite counts beside them (this session's
and All Time Fishing Stats below them), the state and the
last thing the bot did, the live picture of the game with the search zone on it, and the Scores
graph (the clip scores of the current cast). The full status block and the event log live on the
Console tab, so the picture gets the whole width."""

from __future__ import annotations

import re
from typing import Any

from autocastandreel.gui.live_picture import WIDTH, LivePicture
from autocastandreel.gui.presenter import Presenter, View
from autocastandreel.gui.score_graph import ScoreGraph
from autocastandreel.gui.window_picker import pick_window

ZONE_NOTE = (
    "Bobber Detection Zone (BDZ): keep the gear icon inside the green box by looking at the "
    "water where the bobber will land, and then, don't move your camera. The BDZ starts as the "
    "whole window and snaps to where the first gear lands, so it finds the gear faster. After "
    "that it only grows, to take in a gear that lands outside it. You can also drag the corners."
)

LURE_QUESTION = (
    "Is a lure (Shiny Bauble, Nightcrawlers, Aquadynamic Fish Attractor...) already on your\n"
    "fishing pole? Enter the minutes it has left, from the pole's tooltip or the buff timer.\n"
    "The bot then puts no lure on until it runs out. 0 = no lure on, put one on now."
)

PICTURE_SHARE, SCORES_SHARE = 2, 1  # how extra height is split: picture, scores graph
STATUS_CHARS = 30  # the note asks for a fixed width, so a long note never widens the window
# The stats line is "casts N, catches N, misses N, bites N, mm:ss" (events.Stats.as_line).
STATS_RE = re.compile(r"casts (\d+), catches (\d+), misses (\d+), bites (\d+), (\d+:\d+)")
COUNTERS = ("Casts", "Catches", "Missed", "Bites", "Time")
SESSION_HEADER = "Current Fishing Session"
ALLTIME_HEADER = "All Time Fishing Stats"
COUNTER_FONT = ("TkDefaultFont", 11, "bold")


def alltime_values(totals: Any) -> tuple[str, ...]:
    """The all-time counters' values, in COUNTERS order."""
    return (
        str(totals.casts), str(totals.catches), str(totals.misses), str(totals.bites),
        totals.time_text(),
    )  # fmt: skip


class FishPage:
    def __init__(self, parent: Any, presenter: Presenter) -> None:
        import ttkbootstrap as tb

        self.p = presenter
        self.frame = tb.Frame(parent, padding=10)
        # One column that widens with the window: Start/Stop, the game's picture, its note, the
        # Scores graph; extra height is split PICTURE_SHARE : SCORES_SHARE.
        left = self.frame
        left.columnconfigure(0, weight=1)
        left.rowconfigure(2, weight=PICTURE_SHARE)
        left.rowconfigure(4, weight=SCORES_SHARE)
        # Top bar: Start/Stop on the left, the counters centred, a "can't start" message right.
        top = tb.Frame(left)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        top.columnconfigure(1, weight=1)
        buttons = tb.Frame(top)
        buttons.grid(row=0, column=0, sticky="w")
        self.start = tb.Button(
            buttons, text="Start", command=self._start, bootstyle="success", width=10
        )
        self.start.pack(side="left")
        self.stop = tb.Button(
            buttons, text="Stop", command=self.p.stop, bootstyle="danger", width=10,
            state="disabled",
        )  # fmt: skip
        self.stop.pack(side="left", padx=6)
        # Two rows of counters, one grid so their columns line up: this session's, and the
        # All Time Fishing Stats below them. Each row has its header on the left.
        counters = tb.Frame(top)
        counters.grid(row=0, column=1)  # no sticky: centred in the free space
        self.counters: dict[str, Any] = {}
        self.alltime: dict[str, Any] = {}
        rows = ((SESSION_HEADER, self.counters, "primary"), (ALLTIME_HEADER, self.alltime, "info"))
        for row, (header, labels, style) in enumerate(rows):
            tb.Label(counters, text=f"{header}:", bootstyle=style, font=COUNTER_FONT).grid(
                row=row, column=0, sticky="w", padx=(0, 6)
            )
            for col, name in enumerate(COUNTERS, start=1):
                zero = "00:00" if name == "Time" else "0"
                label = tb.Label(counters, text=f"{name}: {zero}", font=COUNTER_FONT)
                label.grid(row=row, column=col, sticky="w", padx=10)
                labels[name] = label
        self.blockers = tb.Label(top, text="", bootstyle="warning")
        self.blockers.grid(row=0, column=2, sticky="e", padx=(6, 0))
        # Second bar: the state badge and what the bot just did (also on the Console tab).
        status = tb.Frame(left)
        status.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        status.columnconfigure(1, weight=1)
        self.state = tb.Label(status, text="IDLE", bootstyle="@secondary", padding=(8, 2))
        self.state.grid(row=0, column=0, sticky="w")
        self.did = tb.Label(
            status, text="", font=("TkDefaultFont", 13, "bold"), justify="left",
            width=STATUS_CHARS,
        )  # fmt: skip
        self.did.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        status.bind("<Configure>", lambda e: self.did.configure(wraplength=max(e.width - 120, 100)))
        self.picture = LivePicture(left, self.p.set_zone, self.p.zone)
        self.picture.canvas.grid(row=2, column=0, sticky="nsew")
        # The note wraps at the page's width, whatever the window's size. It asks for little
        # width itself, so a long note never widens the window.
        note = tb.Label(
            left, text=ZONE_NOTE, bootstyle="warning", anchor="center", justify="center",
            width=STATUS_CHARS, wraplength=WIDTH,
        )  # fmt: skip
        note.grid(row=3, column=0, sticky="ew", pady=(4, 8))
        left.bind("<Configure>", lambda e: note.configure(wraplength=max(e.width - 4, 100)))
        self.graph = ScoreGraph(left)
        self.graph.canvas.grid(row=4, column=0, sticky="nsew")

    def _start(self) -> None:
        reasons = self.p.prerequisites(request=True)
        if reasons:
            self.blockers.configure(text="; ".join(reasons))
            return
        self.blockers.configure(text="")
        pick_window(self.frame, self._start_with)

    def _start_with(self, window: Any) -> None:
        if window is None:
            self.blockers.configure(text="No window picked")
            return
        lure_left = 0.0
        if self.p.cfg.game.lure_key:  # the bot cannot see buffs: ask about one already on
            from tkinter import simpledialog

            answer = simpledialog.askfloat(
                "Lure already on?",
                LURE_QUESTION,
                parent=self.frame,
                initialvalue=0,
                minvalue=0,
                maxvalue=120,
            )
            if answer is None:
                self.blockers.configure(text="Start cancelled")
                return
            lure_left = answer
        self.p.start(window, lure_left_min=lure_left)

    def render(self, view: View) -> None:
        self.state.configure(text=view.state)
        self.did.configure(text=f"Did: {view.did}")
        m = STATS_RE.search(view.stats)
        if m:
            for name, value in zip(COUNTERS, m.groups(), strict=False):
                self.counters[name].configure(text=f"{name}: {value}")
        for name, value in zip(COUNTERS, alltime_values(view.alltime), strict=True):
            self.alltime[name].configure(text=f"{name}: {value}")
        self.start.configure(state="disabled" if view.running else "normal")
        self.stop.configure(state="normal" if view.running else "disabled")
        self.picture.set_upscale(self.p.preview_quality.upscale)
        self.picture.sync_zone(self.p.zone)
        self.picture.show(view.preview, view.running)
        self.graph.show(view.trace, self.p.cfg.run.cast_timeout_s)

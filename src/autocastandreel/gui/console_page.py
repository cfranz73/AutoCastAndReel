"""Console tab: the state badge, what the bot did and will do next, the stats, and the event log
down the rest of the height. It used to be the right-hand column of the Fish tab."""

from __future__ import annotations

from typing import Any

from autocastandreel.gui.presenter import Presenter, View

# The status lines ask for a fixed width, so a long line wraps instead of widening the window.
STATUS_CHARS = 30
LOG_CHARS = 44  # the log's asked-for width; the layout widens it with the window


class ConsolePage:
    def __init__(self, parent: Any, presenter: Presenter) -> None:
        from tkinter.scrolledtext import ScrolledText

        import ttkbootstrap as tb

        self.p = presenter
        self.frame = tb.Frame(parent, padding=10)
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(4, weight=1)
        self.state = tb.Label(self.frame, text="IDLE", bootstyle="@secondary", padding=(8, 2))
        self.state.grid(row=0, column=0, sticky="w")
        self.did = tb.Label(
            self.frame, text="", font=("TkDefaultFont", 13, "bold"), justify="left",
            width=STATUS_CHARS,
        )  # fmt: skip
        self.did.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.next = tb.Label(
            self.frame, text="", font=("TkDefaultFont", 11), justify="left", width=STATUS_CHARS
        )
        self.next.grid(row=2, column=0, sticky="ew", pady=(2, 0))
        self.stats = tb.Label(self.frame, text=presenter.stats, width=STATUS_CHARS)
        self.stats.grid(row=3, column=0, sticky="ew", pady=(2, 8))
        self.log = ScrolledText(self.frame, width=LOG_CHARS, height=6, wrap="word")
        self.log.configure(state="disabled")
        self.log.grid(row=4, column=0, sticky="nsew")
        # the status lines wrap at the page's width, whatever the window's size
        self.frame.bind("<Configure>", lambda e: self._wrap_status(e.width))

    def _wrap_status(self, width: int) -> None:
        for label in (self.did, self.next, self.stats):
            label.configure(wraplength=max(width - 4, 100))

    def render(self, view: View) -> None:
        self.state.configure(text=view.state)
        self.did.configure(text=f"Did: {view.did}")
        self.next.configure(text=f"Next: {view.next}")
        self.stats.configure(text=view.stats)
        if view.new_lines:
            self.log.configure(state="normal")
            for line in view.new_lines:
                self.log.insert("end", line + "\n")
            self.log.see("end")
            self.log.configure(state="disabled")

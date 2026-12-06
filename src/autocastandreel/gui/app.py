"""The ttkbootstrap window: Setup, Fish and Console tabs over one Presenter."""

from __future__ import annotations

import gc
import sys

from autocastandreel import __version__
from autocastandreel.assets import app_icon_ico_path, app_icon_path
from autocastandreel.gui.console_page import ConsolePage
from autocastandreel.gui.fish_page import FishPage
from autocastandreel.gui.presenter import Presenter
from autocastandreel.gui.setup_page import SetupPage

APP_ID = "3GsServices.AutoCastAndReel"  # Windows groups taskbar buttons and picks icons by this
POLL_MS = 50
DEFAULT_SIZE = (1200, 900)  # the window's size at launch, at 96 dpi


class App:
    def __init__(self, presenter: Presenter | None = None) -> None:
        import ttkbootstrap as tb

        self.p = presenter or Presenter()
        _set_taskbar_identity()
        self.root = tb.Window(
            themename="bootstrap-dark", title=f"AutoCastAndReel {__version__}", minsize=(900, 760)
        )
        self._set_icon()
        nb = tb.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.setup = SetupPage(nb, self.p)
        self.fish = FishPage(nb, self.p)
        self.console = ConsolePage(nb, self.p)
        nb.add(self.setup.frame, text="Setup")
        nb.add(self.fish.frame, text="Fish")
        nb.add(self.console.frame, text="Console")
        if not self.p.prerequisites():
            nb.select(1)
        # Open larger than the least the widgets ask for, so the game view has room. Sizes are
        # for a 96 dpi screen and grow with the display's scaling.
        self.root.update_idletasks()
        scale = self.root.winfo_fpixels("1i") / 96
        width = max(self.root.winfo_reqwidth(), round(DEFAULT_SIZE[0] * scale))
        height = max(self.root.winfo_reqheight(), round(DEFAULT_SIZE[1] * scale))
        self.root.geometry(f"{width}x{height}")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._after = self.root.after(POLL_MS, self._tick)

    def _set_icon(self) -> None:
        """Window and taskbar icon. A missing or unreadable file leaves the default icon."""
        import tkinter as tk

        self._icon = None
        try:
            self._icon = tk.PhotoImage(file=str(app_icon_path()))  # kept: Tk drops unreferenced
            self.root.iconphoto(True, self._icon)
        except tk.TclError:
            pass
        if sys.platform == "win32":
            try:
                self.root.iconbitmap(default=str(app_icon_ico_path()))
            except tk.TclError:
                pass
        # ttkbootstrap can set its own icon once the window is idle; set ours again after that.
        self.root.after(250, self._set_icon_again)

    def _set_icon_again(self) -> None:
        import tkinter as tk

        try:
            if self._icon is not None:
                self.root.iconphoto(True, self._icon)
            if sys.platform == "win32":
                self.root.iconbitmap(default=str(app_icon_ico_path()))
        except tk.TclError:
            pass

    def tick(self) -> None:
        view = self.p.poll()
        self.fish.render(view)
        self.console.render(view)

    def _tick(self) -> None:
        try:
            self.tick()
        finally:
            self._after = self.root.after(POLL_MS, self._tick)

    def run(self) -> None:
        try:
            self.root.mainloop()
        finally:
            self.close()

    def close(self) -> None:
        """Stop everything and free the Tk interpreter on this thread.

        Tcl panics (an Illegal-instruction trap) if its interpreter is deleted from another
        thread, which is what happens when a later garbage collection on a worker thread frees
        a window that was merely destroyed. So drop every reference and collect here.
        """
        if self.root is None:
            return
        if self._after is not None:
            self.root.after_cancel(self._after)
            self._after = None
        self.p.shutdown()
        self.root.destroy()
        self.setup = self.fish = self.console = None  # type: ignore[assignment]
        self.root = None  # type: ignore[assignment]
        gc.collect()


def _set_taskbar_identity() -> None:
    """On Windows, give the process its own app id so the taskbar shows this app's icon and
    name instead of grouping it under python.exe. Harmless elsewhere and when it fails."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except (AttributeError, OSError):
        pass


def run() -> None:
    App().run()

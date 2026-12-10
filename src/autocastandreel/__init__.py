"""AutoCastAndReel: a vision-based fishing bot for World of Warcraft: Forever."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("autocastandreel")
except PackageNotFoundError:  # running from a source tree without install
    __version__ = "0.0.0+unknown"

# The version people see: in the window title, `--version` and `doctor`. Set by hand on each
# change as MAJOR.MINOR.PATCH (MMDDYY-NN), NN being that day's change number. `__version__` above
# is the package version git tags give the build tools, and is not shown.
APP_VERSION = "1.12.1 (121026-02)"

"""Entry point for the windowed `AutoCastAndReel-gui` executable.

Runs `AutoCastAndReel gui` with no console.
"""

import sys

from autocastandreel.cli import main

if __name__ == "__main__":
    if "--version" not in sys.argv[1:]:
        sys.argv = [sys.argv[0], "gui", *sys.argv[1:]]
    main()

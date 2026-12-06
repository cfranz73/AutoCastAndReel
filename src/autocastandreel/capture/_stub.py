from __future__ import annotations

import numpy as np

from autocastandreel.capture import WindowRef
from autocastandreel.errors import NotSupported


class StubCapturer:
    def open(self, window: WindowRef) -> None:
        raise NotSupported("screen capture")

    def grab(self, box=None) -> np.ndarray:
        raise NotSupported("screen capture")

    def close(self) -> None:
        return None

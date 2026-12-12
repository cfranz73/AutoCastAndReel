"""The game's red error line (UIErrorsFrame), e.g. "Inventory is full.", seen as pixels.

The bot cannot read text, so it counts bright red pixels in the band near the top middle of the
window where WoW prints errors, and compares that with the same band from just before. A jump
means a new red error appeared."""

from __future__ import annotations

import numpy as np

from autocastandreel.vision.region import Region

# Where WoW prints its red error lines: top middle of the window. Wide and tall enough for any
# UI scale; the comparison with the frame from before keeps red things in the world out.
ERROR_BAND = Region(0.25, 0.06, 0.75, 0.32)
MIN_RED_PX = 40  # at least this many new red pixels count as a new error line
MIN_RED_SHARE = 0.0004  # ...and at least this share of the band


def red_pixels(band_bgr: np.ndarray) -> int:
    """Pixels the colour of WoW's error text: strong red, little green or blue."""
    b = band_bgr[:, :, 0].astype(np.int16)
    g = band_bgr[:, :, 1].astype(np.int16)
    r = band_bgr[:, :, 2].astype(np.int16)
    return int(np.count_nonzero((r >= 190) & (g <= 80) & (b <= 80) & (r - np.maximum(g, b) >= 130)))


def new_red_error(before_bgr: np.ndarray, now_bgr: np.ndarray) -> bool:
    """Whether a red error line showed up in the band between the two grabs of it."""
    grown = red_pixels(now_bgr) - red_pixels(before_bgr)
    need = max(MIN_RED_PX, MIN_RED_SHARE * now_bgr.shape[0] * now_bgr.shape[1])
    return grown >= need

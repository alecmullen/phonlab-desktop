from dataclasses import dataclass, field

import numpy as np

from ui.base.state import State


@dataclass(frozen=True)
class SpectralSliceState(State):
    """One spectrum (a single spectrogram frame), in dB"""

    f: np.ndarray = field(default_factory=lambda: np.zeros(0))  # Hz
    level: np.ndarray = field(default_factory=lambda: np.zeros(0))
    t: float = 0.0  # seconds, of the frame shown

    # The level range to show: fixed for the whole spectrogram window, so the
    # axis does not jump as the cursor moves
    level_min: float = 0.0
    level_max: float = 1.0

    is_showing: bool = False
    is_at_mark: bool = False  # the spectrum is at the mark, not the cursor

    # Hz, where the mouse is over the spectrogram, to mark on the spectrum
    cursor_frequency: float | None = None

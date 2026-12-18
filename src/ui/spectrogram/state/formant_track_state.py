from dataclasses import dataclass, field

import numpy as np

from core.time_series.entity.time_series import TimeSeries
from core.track_formants.measure_formants import FORMANT_COLUMNS
from ui.base.state import State


@dataclass(frozen=True)
class FormantTrackState(State):
    """Formant dots to draw: `sec` is absolute time in the document and
    `formants` has shape (frames, 4), in Hz."""

    sec: np.ndarray = field(default_factory=lambda: np.zeros(0))
    formants: np.ndarray = field(default_factory=lambda: np.zeros((0, 4)))


def to_formant_track_state(track: TimeSeries) -> FormantTrackState:
    """The F1-F4 columns of formants tracked; a formant missing is NaN"""
    blank = np.full(len(track.sec), np.nan)
    formants = np.column_stack(
        [track.columns.get(name, blank) for name in FORMANT_COLUMNS]
    ).reshape(len(track.sec), len(FORMANT_COLUMNS))
    return FormantTrackState(track.sec, formants)

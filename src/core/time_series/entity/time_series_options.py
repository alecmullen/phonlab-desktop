from dataclasses import dataclass

from res.constants import (
    F0_MAX_HZ,
    F0_MIN_HZ,
    F0_STEP_SEC,
    FORMANT_VOICING_THRESHOLD,
)


@dataclass(frozen=True)
class TimeSeriesOptions:
    """How to measure a time series. `f0_min`, `f0_max` (Hz) and `step` (s) are the
    settings of phon.get_f0. With `voiced_only`, the values of the frames that
    phon.VAD() does not find voiced (a probability of voicing above
    `voicing_threshold`, as in formant tracking) are NaN."""

    f0_min: int = F0_MIN_HZ
    f0_max: int = F0_MAX_HZ
    step: float = F0_STEP_SEC
    voiced_only: bool = False
    voicing_threshold: float = FORMANT_VOICING_THRESHOLD

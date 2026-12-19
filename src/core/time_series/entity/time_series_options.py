from collections.abc import Mapping
from dataclasses import dataclass, field

from res.constants import F0_MAX_HZ, F0_MIN_HZ, FORMANT_VOICING_THRESHOLD


@dataclass(frozen=True)
class TimeSeriesOptions:
    """How to measure a time series. `settings` are the function's, by name (see
    SeriesFunction); those not given are its defaults. With `voiced_only`, the values
    of the frames that phon.VAD() does not find voiced (a probability of voicing
    above `voicing_threshold`, as in formant tracking) are NaN."""

    settings: Mapping[str, float] = field(default_factory=dict)
    voiced_only: bool = False
    voicing_threshold: float = FORMANT_VOICING_THRESHOLD

    @property
    def f0_range(self) -> tuple[float, float]:
        """Where VAD looks for voicing: the function's f0 range if it has one"""
        return (
            self.settings.get("f0_min", F0_MIN_HZ),
            self.settings.get("f0_max", F0_MAX_HZ),
        )

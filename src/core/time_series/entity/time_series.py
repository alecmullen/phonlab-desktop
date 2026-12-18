from dataclasses import dataclass, field

import numpy as np


@dataclass(frozen=True)
class TimeSeries:
    """Measurements over time. `sec` is the time of each frame in seconds from the
    start of the recording, in increasing order; `columns` holds one array of
    values per measurement, each as long as `sec`, in the order they were given."""

    sec: np.ndarray = field(default_factory=lambda: np.zeros(0))
    columns: dict[str, np.ndarray] = field(default_factory=dict)

    @property
    def names(self) -> list[str]:
        return list(self.columns)

    def index_at(self, t: float) -> int | None:
        """The frame nearest time `t`, or None if `t` is further than a frame step
        from every frame"""
        n = len(self.sec)
        if n == 0:
            return None
        i = int(np.searchsorted(self.sec, t))
        candidates = [j for j in (i - 1, i) if 0 <= j < n]
        best = min(candidates, key=lambda j: abs(self.sec[j] - t))
        step = float(np.median(np.diff(self.sec))) if n > 1 else 0.0
        if abs(self.sec[best] - t) > max(step, 1e-9):
            return None
        return best

    def values_at(self, t: float) -> dict[str, float] | None:
        """The value of each column at the frame nearest time `t`"""
        i = self.index_at(t)
        if i is None:
            return None
        return {name: float(values[i]) for name, values in self.columns.items()}

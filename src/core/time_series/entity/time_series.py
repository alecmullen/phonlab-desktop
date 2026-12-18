from dataclasses import dataclass, field

import numpy as np


@dataclass(frozen=True)
class TimeSeries:
    """Measurements over time. `sec` is the time of each frame in seconds from the
    start of the recording, in increasing order; `columns` holds one array of
    values per measurement, each as long as `sec`, in the order they were given.
    `attrs` holds facts about the whole measurement, as a DataFrame's `attrs` do
    (the LPC order formants were tracked with, say)."""

    sec: np.ndarray = field(default_factory=lambda: np.zeros(0))
    columns: dict[str, np.ndarray] = field(default_factory=dict)
    attrs: dict[str, float] = field(default_factory=dict)

    @property
    def names(self) -> list[str]:
        return list(self.columns)

    def merged_with(self, other: "TimeSeries") -> "TimeSeries":
        """This series and `other`, whose frames may fall anywhere among these
        (pieces of a recording are measured out of order). A column only one of
        them has is NaN in the other's frames; `attrs` this series has win."""
        sec = np.concatenate([self.sec, other.sec])
        order = np.argsort(sec, kind="stable")
        columns = {
            name: np.concatenate([_values(self, name), _values(other, name)])[order]
            for name in dict.fromkeys(self.names + other.names)
        }
        return TimeSeries(sec[order], columns, other.attrs | self.attrs)

    def between(self, start: float, end: float) -> "TimeSeries":
        """The frames from time `start` to time `end`, inclusive"""
        first = int(np.searchsorted(self.sec, start, side="left"))
        last = int(np.searchsorted(self.sec, end, side="right"))
        return TimeSeries(
            self.sec[first:last],
            {name: values[first:last] for name, values in self.columns.items()},
            self.attrs,
        )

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


def _values(series: TimeSeries, name: str) -> np.ndarray:
    """A column's values, or NaN in every frame if the series has no such column"""
    if name in series.columns:
        return np.asarray(series.columns[name], dtype=float)
    return np.full(len(series.sec), np.nan)

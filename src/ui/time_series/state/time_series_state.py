from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from core.time_series.entity.time_series import TimeSeries
from core.time_series.entity.time_series_options import TimeSeriesOptions
from res.constants import (
    F0_MAX_HZ,
    F0_MIN_HZ,
    F0_STEP_SEC,
    FORMANT_VOICING_THRESHOLD,
)
from ui.base.state import State


@dataclass(frozen=True)
class TimeSeriesSourceState(State):
    """Where a time-series pane takes its data from: the phonlab function `name`
    run on the recording, or with a `path`, a file of data, `name` then being its
    kind of file in the project (empty for any other file). `f0_min`, `f0_max` (Hz)
    and `step` (s) are the settings of phon.get_f0; VAD looks for voicing in the
    same range. With `voiced_only`, frames phon.VAD() finds voiceless are blank."""

    name: str
    path: str = ""
    f0_min: int = F0_MIN_HZ
    f0_max: int = F0_MAX_HZ
    step: float = F0_STEP_SEC
    voiced_only: bool = False
    voicing_threshold: float = FORMANT_VOICING_THRESHOLD

    @property
    def is_file(self) -> bool:
        return bool(self.path)

    @property
    def label(self) -> str:
        return Path(self.path).name if self.is_file else f"phon.{self.name}"


@dataclass(frozen=True)
class TimeSeriesFileState(State):
    """A file of time-series data that goes with the recording, of the kind of file
    `kind` in the project"""

    kind: str
    path: str


def to_time_series_options(source: TimeSeriesSourceState) -> TimeSeriesOptions:
    return TimeSeriesOptions(
        source.f0_min,
        source.f0_max,
        source.step,
        source.voiced_only,
        source.voicing_threshold,
    )


@dataclass(frozen=True)
class TraceState(State):
    """One column of the data, drawn as a line"""

    name: str
    values: np.ndarray


@dataclass(frozen=True)
class TimeSeriesState(State):
    """What a time-series pane shows. With no `source` the pane is empty and offers
    to choose one. `available` names every column the source has; `traces` are
    those shown, in the source's order. `sec` holds the time of each frame."""

    source: TimeSeriesSourceState | None = None
    sec: np.ndarray = field(default_factory=lambda: np.zeros(0))
    available: tuple[str, ...] = ()
    traces: tuple[TraceState, ...] = ()
    is_loading: bool = False
    error: str = ""


@dataclass(frozen=True)
class TimeSeriesExported(State):
    """Data of the kind `kind` (a phonlab function's name) was exported to `folder`,
    where data of that kind is exported next"""

    kind: str
    folder: str


@dataclass(frozen=True)
class TimeSeriesPlanEntry(State):
    """The kind of source a pane had, to give the same pane of another recording:
    a phonlab function and its settings, or with `from_file`, the recording's own
    file of the kind of file `source.name` (`source.path` is then empty); and the
    `columns` shown"""

    source: TimeSeriesSourceState
    from_file: bool = False
    columns: tuple[str, ...] = ()


@dataclass(frozen=True)
class TimeSeriesPlanState(State):
    """The kind of source of each of a document's panes, top to bottom; None for a
    pane that has none another recording could have. Sent when the user chooses."""

    entries: tuple[TimeSeriesPlanEntry | None, ...]


@dataclass(frozen=True)
class TimeSeriesSourceChosen(State):
    """The user gave a pane a source, or chose what it shows of it"""


def to_time_series_state(
    source: TimeSeriesSourceState, series: TimeSeries, shown: list[str]
) -> TimeSeriesState:
    return TimeSeriesState(
        source=source,
        sec=series.sec,
        available=tuple(series.names),
        traces=tuple(
            TraceState(name, series.columns[name])
            for name in shown
            if name in series.columns
        ),
    )

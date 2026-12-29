from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from core.time_series.entity.series_setting import SeriesSetting
from core.time_series.entity.time_series import TimeSeries
from core.time_series.entity.time_series_options import TimeSeriesOptions
from res.constants import FORMANT_VOICING_THRESHOLD
from ui.base.state import State


@dataclass(frozen=True)
class TimeSeriesSourceState(State):
    """Where a time-series pane takes its data from: the phonlab function `name`
    run on the recording, or with a `path`, a file of data, `name` then being its
    kind of file in the project (empty for any other file). `settings` are the
    function's, by name; those not given are its defaults. VAD looks for voicing in
    the function's f0 range, if it has one. With `voiced_only`, frames phon.VAD()
    finds voiceless are blank."""

    name: str
    path: str = ""
    settings: dict[str, float] = field(default_factory=dict)
    voiced_only: bool = False
    voicing_threshold: float = FORMANT_VOICING_THRESHOLD

    @property
    def is_file(self) -> bool:
        return bool(self.path)

    @property
    def label(self) -> str:
        return Path(self.path).name if self.is_file else f"phon.{self.name}"


@dataclass(frozen=True)
class SeriesSettingState(State):
    """One setting of a function, as the settings dialog shows it (see core's
    SeriesSetting)"""

    name: str
    label: str
    default: float
    minimum: float = 0.0
    maximum: float = 0.0
    unit: str = ""
    scale: float = 1.0
    decimals: int = 0


def to_series_setting_state(setting: SeriesSetting) -> SeriesSettingState:
    return SeriesSettingState(
        setting.name,
        setting.label,
        setting.default,
        setting.minimum,
        setting.maximum,
        setting.unit,
        setting.scale,
        setting.decimals,
    )


@dataclass(frozen=True)
class TimeSeriesFileState(State):
    """A file of time-series data that goes with the recording, of the kind of file
    `kind` in the project"""

    kind: str
    path: str


def to_time_series_options(source: TimeSeriesSourceState) -> TimeSeriesOptions:
    return TimeSeriesOptions(
        dict(source.settings), source.voiced_only, source.voicing_threshold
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


def to_plan_dict(entry: TimeSeriesPlanEntry | None) -> dict[str, Any]:
    """A pane's kind of source as a project's file keeps it; {} for none"""
    if entry is None:
        return {}
    source = entry.source
    return {
        "kind": "file" if entry.from_file else "function",
        "name": source.name,
        "settings": dict(source.settings),
        "voiced_only": source.voiced_only,
        "voicing_threshold": source.voicing_threshold,
        "columns": list(entry.columns),
    }


def from_plan_dict(data: dict[str, Any]) -> TimeSeriesPlanEntry | None:
    """A pane's kind of source as a project's file keeps it; None for none, or for
    what cannot be read"""
    kind, name = data.get("kind"), data.get("name")
    if kind not in ("function", "file") or not isinstance(name, str):
        return None
    settings = data.get("settings")
    if not isinstance(settings, dict):
        # as saved before settings were kept by name
        settings = {
            key: data[key] for key in ("f0_min", "f0_max", "step") if key in data
        }
    voiced_only = data.get("voiced_only", False)
    threshold = data.get("voicing_threshold", FORMANT_VOICING_THRESHOLD)
    columns = data.get("columns", [])
    if not (
        isinstance(voiced_only, bool)
        and isinstance(threshold, int | float)
        and isinstance(columns, list)
    ):
        return None
    source = TimeSeriesSourceState(
        name,
        settings={
            str(key): value
            for key, value in settings.items()
            if isinstance(value, int | float)
        },
        voiced_only=voiced_only,
        voicing_threshold=threshold,
    )
    columns = tuple(str(column) for column in columns)
    return TimeSeriesPlanEntry(source, kind == "file", columns)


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

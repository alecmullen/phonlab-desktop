from dataclasses import dataclass

from core.time_series.entity.series_format import SeriesFormat


@dataclass(frozen=True)
class TimeSeriesFile:
    """A file of time-series data that goes with a recording: `kind` is the name of
    its kind of file in the project's layout, `path` where it is, and
    `series_format` how the project reads it (None: work it out)"""

    kind: str
    path: str
    series_format: SeriesFormat | None = None

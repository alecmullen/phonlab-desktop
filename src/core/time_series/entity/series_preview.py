from dataclasses import dataclass

from core.time_series.entity.series_format import SeriesFormat


@dataclass(frozen=True)
class ColumnSummary:
    """The middle and range of the numbers in a column, for telling what it holds;
    None for a column with no numbers"""

    median: float | None
    low: float | None
    high: float | None


@dataclass(frozen=True)
class SeriesPreview:
    """What a text file of time-series data looks like read as `format`, for the
    user to check: its first rows, how many rows it has, and a summary of each
    column"""

    format: SeriesFormat
    rows: list[list[str]]
    n_rows: int
    summaries: tuple[ColumnSummary, ...]

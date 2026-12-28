import numpy as np

from core.text_table.delimited_text import (
    WHITESPACE,
    detect_delimiter,
    guess_skip,
    number,
    split_row,
)
from core.time_series.entity.series_format import SeriesFormat
from res.constants import TIME_COLUMN_NAMES, TIME_SERIES_DURATION_SLACK


def default_names(n_columns: int) -> tuple[str, ...]:
    """Names for the columns of a file that has none: col1, col2, ..."""
    return tuple(f"col{i + 1}" for i in range(n_columns))


def data_rows(lines: list[str], series_format: SeriesFormat) -> list[list[str]]:
    """The fields of each line of data"""
    return [
        split_row(line, series_format.delimiter) for line in lines[series_format.skip :]
    ]


def guess_series_format(
    lines: list[str],
    duration: float | None,
    delimiter: str | None = None,
    skip: int | None = None,
) -> SeriesFormat:
    """Work out how the non-empty `lines` of a time-series file are laid out, but for
    the `delimiter` and number of lines to `skip` if given. The line before the data
    names the columns if it has a name for each that is not all numbers. The time
    column is the one with a usual name for time, else the first that increases
    and stays within the audio's `duration` (s) if known, else the first."""
    if not lines:
        raise ValueError("Nothing to read")
    delimiter = delimiter or detect_delimiter(lines)
    skip = guess_skip(lines, delimiter) if skip is None else skip
    rows = data_rows(lines, SeriesFormat(delimiter, skip))
    if not rows:
        raise ValueError(f"No data after {skip} lines")
    width = max(len(row) for row in rows)

    names = default_names(width)
    if skip > 0 and (delimiter != WHITESPACE or skip == 1):
        above = split_row(lines[skip - 1], delimiter)
        if len(above) == width and any(number(field) is None for field in above):
            names = tuple(above)
    return SeriesFormat(
        delimiter, skip, names, guess_time_column(names, rows, duration)
    )


def guess_time_column(
    names: tuple[str, ...], rows: list[list[str]], duration: float | None
) -> int:
    for c, name in enumerate(names):
        if name.strip().lower() in TIME_COLUMN_NAMES:
            return c
    for c in range(len(names)):
        if is_time(column_values(rows, c), duration):
            return c
    return 0


def column_values(rows: list[list[str]], c: int) -> np.ndarray:
    """Column `c` of `rows` as numbers, NaN where a field is missing or not a
    number"""
    values = [number(row[c]) if c < len(row) else None for row in rows]
    return np.array([np.nan if v is None else v for v in values], dtype=float)


def is_time(values: np.ndarray, duration: float | None) -> bool:
    """Whether `values` can be the times of frames: all numbers, at least two,
    increasing, from 0 on, and no later than the end of the audio if known"""
    if len(values) < 2 or np.isnan(values).any():
        return False
    if values[0] < 0 or not np.all(np.diff(values) > 0):
        return False
    return duration is None or bool(values[-1] <= duration * TIME_SERIES_DURATION_SLACK)

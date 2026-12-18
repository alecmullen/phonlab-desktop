import numpy as np

from core.base.use_case_sync import UseCaseSync
from core.text_table.delimited_text import read_lines
from core.time_series.entity.series_format import SeriesFormat
from core.time_series.entity.time_series import TimeSeries
from core.time_series.series_format import (
    column_values,
    data_rows,
    default_names,
    guess_series_format,
)


class ReadTimeSeriesFile(UseCaseSync[TimeSeries]):
    """Read a text file of time-series data laid out as `series_format` says, or as
    worked out from the file (see guess_series_format). A field that is not a
    number is NaN. Frames are put in time order; those with no time are left out.
    Raises ValueError if the file has no data."""

    def __call__(
        self,
        path: str,
        series_format: SeriesFormat | None = None,
        duration: float | None = None,
    ) -> TimeSeries:
        lines = read_lines(path)
        series_format = series_format or guess_series_format(lines, duration)
        rows = data_rows(lines, series_format)
        if not rows:
            raise ValueError(f"No data in {path}")

        width = max(len(row) for row in rows)
        names = series_format.names or default_names(width)
        sec = column_values(rows, series_format.time_column)
        keep = ~np.isnan(sec)
        order = sec[keep].argsort(kind="stable")
        columns = {
            name: column_values(rows, c)[keep][order]
            for c, name in enumerate(names)
            if c != series_format.time_column and c < width
        }
        return TimeSeries(sec[keep][order], columns)

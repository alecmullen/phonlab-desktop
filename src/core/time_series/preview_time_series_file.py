from dataclasses import replace

import numpy as np

from core.base.use_case_sync import UseCaseSync
from core.text_table.delimited_text import audio_duration, read_lines
from core.time_series.entity.series_format import SeriesFormat
from core.time_series.entity.series_preview import ColumnSummary, SeriesPreview
from core.time_series.series_format import (
    column_values,
    data_rows,
    default_names,
    guess_series_format,
)
from res.constants import SERIES_PREVIEW_ROWS


def summarize(values: np.ndarray) -> ColumnSummary:
    finite = values[np.isfinite(values)]
    if len(finite) == 0:
        return ColumnSummary(None, None, None)
    return ColumnSummary(
        float(np.median(finite)), float(finite.min()), float(finite.max())
    )


class PreviewTimeSeriesFile(UseCaseSync[SeriesPreview]):
    """How a text file of time-series data reads: as `series_format` says if it is
    given; else as worked out from the file and the length of the audio at
    `audio_path`, but for the `delimiter` and number of lines to `skip` if they are
    given. Raises ValueError if the file has no data."""

    def __call__(
        self,
        path: str,
        audio_path: str | None = None,
        series_format: SeriesFormat | None = None,
        delimiter: str | None = None,
        skip: int | None = None,
    ) -> SeriesPreview:
        lines = read_lines(path)
        if series_format is None:
            series_format = guess_series_format(
                lines, audio_duration(audio_path), delimiter, skip
            )
        rows = data_rows(lines, series_format)
        if not rows:
            raise ValueError(f"No data after {series_format.skip} lines of {path}")
        width = max(len(row) for row in rows)
        if len(series_format.names) != width:
            # A name for each column there is, numbered where there is none
            given = series_format.names[:width]
            series_format = replace(
                series_format,
                names=(*given, *default_names(width)[len(given) :]),
                time_column=min(series_format.time_column, width - 1),
            )
        return SeriesPreview(
            series_format,
            rows[:SERIES_PREVIEW_ROWS],
            len(rows),
            tuple(summarize(column_values(rows, c)) for c in range(width)),
        )

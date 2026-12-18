from pathlib import Path

import numpy as np

from core.time_series.entity.time_series import TimeSeries
from core.time_series.write_time_series_csv import WriteTimeSeriesCsv


def test_every_column_is_written_after_the_time(tmp_path: Path):
    series = TimeSeries(
        np.array([0.0, 0.005]),
        {"f0": np.array([100.0, np.nan]), "rms": np.array([1.5, 2.0])},
    )
    path = tmp_path / "a.csv"

    WriteTimeSeriesCsv()(series, str(path))

    assert path.read_text().splitlines() == [
        "sec,f0,rms",
        "0.0,100.0,1.5",
        "0.005,,2.0",
    ]

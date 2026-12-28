from pathlib import Path

import numpy as np
import pytest

from core.time_series.entity.series_format import SeriesFormat
from core.time_series.read_time_series_file import ReadTimeSeriesFile


def write(tmp_path: Path, text: str) -> str:
    path = tmp_path / "data.txt"
    path.write_text(text)
    return str(path)


def test_a_csv_is_read_with_its_names(tmp_path: Path):
    path = write(tmp_path, "sec,f0,rms\n0.0,100,1\n0.01,110,2\n")

    series = ReadTimeSeriesFile()(path)

    assert series.sec.tolist() == [0.0, 0.01]
    assert series.names == ["f0", "rms"]
    assert series.columns["f0"].tolist() == [100.0, 110.0]


def test_fields_that_are_not_numbers_are_nan(tmp_path: Path):
    path = write(tmp_path, "time\tf0\n0.0\t--undefined--\n0.01\t120\n")

    series = ReadTimeSeriesFile()(path)

    f0 = series.columns["f0"]
    assert np.isnan(f0[0]) and f0[1] == 120.0


def test_a_format_given_is_used_names_and_all(tmp_path: Path):
    path = write(tmp_path, "100 0.0\n110 0.01\n120 0.02\n")
    series_format = SeriesFormat(" ", 0, ("pitch", "t"), 1)

    series = ReadTimeSeriesFile()(path, series_format)

    assert series.sec.tolist() == [0.0, 0.01, 0.02]
    assert series.names == ["pitch"]


def test_frames_are_put_in_order_and_those_with_no_time_left_out(tmp_path: Path):
    path = write(tmp_path, "0.2 3\n0.1 2\nx 9\n0.0 1\n")
    series_format = SeriesFormat(" ", 0, ("t", "v"), 0)

    series = ReadTimeSeriesFile()(path, series_format)

    assert series.sec.tolist() == [0.0, 0.1, 0.2]
    assert series.columns["v"].tolist() == [1.0, 2.0, 3.0]


def test_a_file_with_no_data_cannot_be_read(tmp_path: Path):
    with pytest.raises(ValueError):
        ReadTimeSeriesFile()(write(tmp_path, "\n\n"))

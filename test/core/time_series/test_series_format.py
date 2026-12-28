import numpy as np
import pytest

from core.text_table.delimited_text import WHITESPACE
from core.time_series.entity.series_format import SeriesFormat
from core.time_series.series_format import guess_series_format, is_time


def test_a_csv_with_names():
    lines = ["sec,f0,rms", "0.0,100,1", "0.01,110,2", "0.02,120,3"]

    assert guess_series_format(lines, None) == SeriesFormat(
        ",", 1, ("sec", "f0", "rms"), 0
    )


def test_a_tab_separated_file_with_time_named_but_not_first():
    lines = ["f0\tTime", "100\t0.5", "110\t0.6"]

    series_format = guess_series_format(lines, None)

    assert series_format.delimiter == "\t"
    assert series_format.names == ("f0", "Time")
    assert series_format.time_column == 1


def test_a_file_with_no_names_gets_numbered_ones():
    lines = ["0.0 100 1", "0.01 110 2", "0.02 120 3"]

    assert guess_series_format(lines, None) == SeriesFormat(
        WHITESPACE, 0, ("col1", "col2", "col3"), 0
    )


def test_with_no_names_the_time_is_the_first_increasing_column_within_the_audio():
    # col1 is a count of frames, too large for 1 s of audio; col2 is in seconds
    lines = ["10,0.10,100", "20,0.20,110", "30,0.30,90"]

    assert guess_series_format(lines, duration=1.0).time_column == 1
    assert guess_series_format(lines, duration=None).time_column == 0


def test_lines_before_the_data_are_skipped():
    lines = [
        "File type = pitch track",
        "Made by: some script",
        "time f0",
        "0.0 --undefined--",
        "0.01 120",
    ]

    series_format = guess_series_format(lines, None)

    assert series_format.skip == 3
    assert series_format.names == ("col1", "col2")  # spaces: names only if one line


def test_a_file_with_nothing_in_it_cannot_be_read():
    with pytest.raises(ValueError):
        guess_series_format([], None)


@pytest.mark.parametrize(
    ("values", "duration", "expected"),
    [
        ([0.0, 0.1, 0.2], None, True),
        ([0.0, 0.1, 0.2], 0.2, True),
        ([0.0, 0.1, 5.0], 1.0, False),  # past the end of the audio
        ([0.2, 0.1, 0.3], None, False),  # not increasing
        ([-0.1, 0.0, 0.1], None, False),
        ([0.0, np.nan, 0.2], None, False),
        ([0.0], None, False),
    ],
)
def test_is_time(values: list[float], duration: float | None, expected: bool):
    assert is_time(np.array(values), duration) is expected

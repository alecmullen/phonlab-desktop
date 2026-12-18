from pathlib import Path

import pytest
from support.audio_files import write_wavs

from core.text_table.delimited_text import WHITESPACE
from core.time_series.entity.series_format import SeriesFormat
from core.time_series.entity.series_preview import ColumnSummary
from core.time_series.preview_time_series_file import PreviewTimeSeriesFile


def write(tmp_path: Path, text: str) -> str:
    path = tmp_path / "s01_f0.txt"
    path.write_text(text)
    return str(path)


def test_a_file_with_no_names_shows_a_summary_of_each_column(tmp_path: Path):
    path = write(tmp_path, "0.00 100 5\n0.01 120 x\n0.02 140 7\n0.03 160 9\n")

    preview = PreviewTimeSeriesFile()(path)

    assert preview.format == SeriesFormat(WHITESPACE, 0, ("col1", "col2", "col3"), 0)
    assert preview.n_rows == 4
    assert preview.rows[1] == ["0.01", "120", "x"]
    assert preview.summaries[1] == ColumnSummary(130.0, 100.0, 160.0)
    assert preview.summaries[2] == ColumnSummary(7.0, 5.0, 9.0)  # x left out


def test_the_time_column_is_found_with_the_length_of_the_audio(tmp_path: Path):
    # col1 counts frames, more than the 1 s of audio; col2 is the time
    path = write(tmp_path, "10,0.1,100\n20,0.2,110\n30,0.3,90\n")
    write_wavs(tmp_path, ["s01.wav"], frames=8000, fs=8000)  # 1 s

    preview = PreviewTimeSeriesFile()(path, str(tmp_path / "s01.wav"))

    assert preview.format.time_column == 1


def test_the_delimiter_and_lines_to_skip_given_are_kept(tmp_path: Path):
    path = write(tmp_path, "made by a script\nt,f0\n0.0,100\n0.1,110\n")

    preview = PreviewTimeSeriesFile()(path, delimiter=",", skip=2)

    assert preview.format.skip == 2
    assert preview.format.names == ("t", "f0")
    assert preview.n_rows == 2


def test_a_format_given_gets_a_name_for_every_column(tmp_path: Path):
    path = write(tmp_path, "0.0 100 1\n0.1 110 2\n")

    preview = PreviewTimeSeriesFile()(path, series_format=SeriesFormat(" ", 0, ("t",)))

    assert preview.format.names == ("t", "col2", "col3")


def test_a_column_with_no_numbers_has_no_summary(tmp_path: Path):
    path = write(tmp_path, "time,note\n0.0,a\n0.1,b\n")

    assert PreviewTimeSeriesFile()(path).summaries[1] == ColumnSummary(None, None, None)


def test_a_file_with_no_data_cannot_be_previewed(tmp_path: Path):
    with pytest.raises(ValueError):
        PreviewTimeSeriesFile()(write(tmp_path, "one line\n"), skip=1)

from dataclasses import replace
from pathlib import Path

from pytestqt.qtbot import QtBot
from support.audio_files import write_wavs
from support.view_models import make_project_layout_view_model

from core.project_layout.project_layout_file import LoadProjectLayout
from core.time_series.entity.series_format import SeriesFormat
from ui.project_layout.component.series_format_dialog import SeriesFormatDialog
from ui.project_layout.project_layout_view_model import ProjectLayoutViewModel


def series_project(root: Path) -> Path:
    """Recordings 1 s long, each with a pitch track with no line of names: a frame
    count, the time, f0 and a probability of voicing"""
    write_wavs(root, ["s1.wav", "s2.wav"], frames=8000, fs=8000)
    for stem in ("s1", "s2"):
        (root / f"{stem}_f0.txt").write_text(
            "10 0.01 100 0.9\n11 0.02 120 0.8\n12 0.03 140 0.1\n"
        )
    return root


def series_role(root: Path) -> tuple[ProjectLayoutViewModel, int]:
    view_model = make_project_layout_view_model(str(root))
    view_model.prepare()
    index = next(
        i for i, c in enumerate(view_model.candidates) if c.role.name == "f0_txt"
    )
    view_model.set_role_kind(index, "time_series")
    return view_model, index


def test_the_file_is_read_with_a_summary_of_each_column(tmp_path: Path):
    view_model, index = series_role(series_project(tmp_path))

    state = view_model.series_format(index)

    assert state.file_name == "s1_f0.txt"
    assert (state.delimiter, state.skip, state.n_rows) == (" ", 0, 3)
    assert [c.name for c in state.columns] == ["col1", "col2", "col3", "col4"]
    assert state.time_column == 1  # frames 10 to 12 go past the 1 s of audio
    assert (state.columns[2].median, state.columns[2].value_range) == (
        "120",
        "100 – 140",
    )
    assert state.problem == ""


def test_the_names_and_time_column_given_are_kept_and_saved(tmp_path: Path):
    view_model, index = series_role(series_project(tmp_path))

    view_model.set_role_series(index, " ", 0, ["frame", "t", "f0", ""], 1)
    view_model.save_project_layout()

    expected = SeriesFormat(" ", 0, ("frame", "t", "f0", "col4"), 1)
    assert view_model.candidates[index].role.series == expected
    state = view_model.series_format(index)
    assert [c.name for c in state.columns] == ["frame", "t", "f0", "col4"]
    assert state.time_column == 1
    [role] = LoadProjectLayout()(str(tmp_path)).data_files
    assert role.series == expected


def test_a_kind_with_no_files_says_so(tmp_path: Path):
    view_model, index = series_role(series_project(tmp_path))
    view_model.resolved = replace(view_model.resolved, recordings=[])

    assert view_model.series_format(index).problem


def test_the_dialog_shows_the_columns_and_gives_the_names_typed(
    qtbot: QtBot, tmp_path: Path
):
    view_model, index = series_role(series_project(tmp_path))
    dialog = SeriesFormatDialog(view_model, index)
    qtbot.addWidget(dialog)

    assert dialog.table.columnCount() == 4
    median = dialog.table.item(1, 2)
    assert median is not None and median.text() == "120"
    assert dialog.time_combo.currentIndex() == 1

    dialog.name_edits[1].setText("t")
    dialog.name_edits[1].textEdited.emit("t")

    assert dialog.names() == ["col1", "t", "col3", "col4"]
    assert dialog.time_combo.currentText() == "t"
    ok = dialog.ok_button
    assert ok is not None and ok.isEnabled()


def test_changing_the_delimiter_reads_the_file_again(qtbot: QtBot, tmp_path: Path):
    view_model, index = series_role(series_project(tmp_path))
    dialog = SeriesFormatDialog(view_model, index)
    qtbot.addWidget(dialog)

    dialog.delimiter_combo.setCurrentIndex(dialog.delimiter_combo.findData(","))
    dialog.reload()

    assert dialog.delimiter() == ","
    assert dialog.table.columnCount() == 1

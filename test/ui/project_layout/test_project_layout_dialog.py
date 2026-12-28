from pathlib import Path

import pytest
from PyQt6.QtWidgets import QDialog
from pytestqt.qtbot import QtBot
from support.audio_files import textgrid_with_tiers
from support.project_tree import make_tree, talker_tree
from support.view_models import make_project_layout_view_model

from ui.project_layout.component.annotation_table_dialog import AnnotationTableDialog
from ui.project_layout.component.series_format_dialog import SeriesFormatDialog
from ui.project_layout.project_layout_dialog import ProjectLayoutDialog


def make_dialog(qtbot: QtBot, root: Path) -> ProjectLayoutDialog:
    view_model = make_project_layout_view_model(str(root))
    view_model.prepare()
    dialog = ProjectLayoutDialog(view_model)
    qtbot.addWidget(dialog)
    return dialog


def test_dialog_summarizes_the_project(qtbot: QtBot, tmp_path: Path):
    talker_tree(tmp_path, annotated=2)

    dialog = make_dialog(qtbot, tmp_path)

    assert "8 audio files" in dialog.summary_label.text()
    assert "4 audio files have no annotation" in dialog.unpaired_audio_label.text()
    assert dialog.preview_table.rowCount() == 8


def test_leave_out_checkbox_updates_the_import(qtbot: QtBot, tmp_path: Path):
    talker_tree(tmp_path, annotated=2)
    dialog = make_dialog(qtbot, tmp_path)

    dialog.leave_out_check.setChecked(True)

    assert dialog.view_model.resolved.report.n_recordings == 4
    assert dialog.preview_table.rowCount() == 4


def test_leave_out_checkbox_is_disabled_when_everything_is_paired(
    qtbot: QtBot, tmp_path: Path
):
    talker_tree(tmp_path)

    dialog = make_dialog(qtbot, tmp_path)

    assert dialog.leave_out_check.isEnabled() is False


def test_folder_level_edit_changes_the_variable_name(qtbot: QtBot, tmp_path: Path):
    talker_tree(tmp_path)
    dialog = make_dialog(qtbot, tmp_path)
    edit = dialog.levels_group.findChildren(type(dialog.template_edit))[0]

    edit.setText("condition")
    edit.editingFinished.emit()

    assert "condition" in dialog.state.preview_headers


def test_template_typed_by_the_user_is_applied(qtbot: QtBot, tmp_path: Path):
    talker_tree(tmp_path)
    dialog = make_dialog(qtbot, tmp_path)

    qtbot.keyClicks(dialog.template_edit, "{*}_{item:d}")

    assert "item" in dialog.state.preview_headers
    assert dialog.template_status.text() == ""


def test_invalid_template_disables_import_and_shows_the_error(
    qtbot: QtBot, tmp_path: Path
):
    talker_tree(tmp_path)
    dialog = make_dialog(qtbot, tmp_path)

    qtbot.keyClicks(dialog.template_edit, "{oops")

    assert dialog.template_status.text() != ""
    assert dialog.import_button is not None
    assert dialog.import_button.isEnabled() is False


def test_accepting_saves_the_layout(qtbot: QtBot, tmp_path: Path):
    talker_tree(tmp_path, annotated=2)
    dialog = make_dialog(qtbot, tmp_path)

    dialog.accept_layout()

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert "[import]" in (tmp_path / "phonlab.toml").read_text()


def test_review_asks_nothing_of_a_project_that_needs_no_decisions(
    qtbot: QtBot, tmp_path: Path
):
    make_tree(tmp_path, ["a.wav", "a.TextGrid"])
    view_model = make_project_layout_view_model(str(tmp_path))

    assert ProjectLayoutDialog.review_layout(view_model) is True

    assert "[import]" in (tmp_path / "phonlab.toml").read_text()


def test_data_file_kinds_are_listed_with_counts(qtbot: QtBot, tmp_path: Path):
    talker_tree(tmp_path)

    dialog = make_dialog(qtbot, tmp_path)

    assert [r.n_files for r in dialog.state.roles] == [8, 8]


def test_channels_group_offers_the_sets_and_talker_names(qtbot: QtBot, tmp_path: Path):
    make_tree(tmp_path, ["a_L.wav", "a_R.wav", "b_L.wav", "b_R.wav", "a.TextGrid"])
    (tmp_path / "a.TextGrid").write_text(
        textgrid_with_tiers(["Ann - words", "Bob - words"])
    )
    dialog = make_dialog(qtbot, tmp_path)

    assert dialog.channels_group.isHidden() is False
    assert dialog.channels_check.isChecked() is False
    assert dialog.channels_table.isEnabled() is False

    dialog.channels_check.setChecked(True)

    assert dialog.channels_table.isEnabled() is True
    assert dialog.view_model.resolved.report.n_audio == 2
    assert [combo.currentText() for combo in dialog.talker_combos] == ["Ann", "Bob"]
    assert [
        dialog.talker_combos[0].itemText(i)
        for i in range(dialog.talker_combos[0].count())
    ] == ["", "Ann", "Bob"]


def test_typing_a_talker_name_for_a_channel(qtbot: QtBot, tmp_path: Path):
    make_tree(tmp_path, ["a_L.wav", "a_R.wav", "b_L.wav", "b_R.wav"])
    dialog = make_dialog(qtbot, tmp_path)
    dialog.channels_check.setChecked(True)

    dialog.talker_combos[1].setEditText("Zed")
    dialog.talker_combos[1].lineEdit().editingFinished.emit()

    assert dialog.view_model.channel_roles[1].talker == "Zed"


def test_projects_without_channel_sets_hide_the_channels_group(
    qtbot: QtBot, tmp_path: Path
):
    talker_tree(tmp_path)

    dialog = make_dialog(qtbot, tmp_path)

    assert dialog.channels_group.isHidden() is True


def test_extra_files_can_be_made_tiers_in_the_dialog(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    asked: list[int] = []
    monkeypatch.setattr(
        AnnotationTableDialog,
        "edit",
        staticmethod(
            lambda view_model, index, parent=None: asked.append(index) or True
        ),
    )
    make_tree(tmp_path, ["s1.wav", "s1_phn.txt", "s2.wav", "s2_phn.txt"])
    dialog = make_dialog(qtbot, tmp_path)
    kind, tier, columns = dialog.role_widgets[0]
    assert (tier.isEnabled(), columns.isEnabled()) == (False, False)

    kind.setCurrentIndex(kind.findData("annotation"))
    tier.setText("Phone")
    tier.editingFinished.emit()

    assert asked == [0]  # asked how the file is read as soon as it is an annotation
    assert (tier.isEnabled(), columns.isEnabled()) == (True, True)
    assert dialog.view_model.resolved.report.n_annotated == 2
    assert dialog.view_model.layout.data_files[0].tier == "Phone"

    columns.click()

    assert asked == [0, 0]  # and again when the user asks


def test_extra_files_can_be_made_time_series_in_the_dialog(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    asked: list[int] = []
    monkeypatch.setattr(
        SeriesFormatDialog,
        "edit",
        staticmethod(
            lambda view_model, index, parent=None: asked.append(index) or True
        ),
    )
    make_tree(tmp_path, ["s1.wav", "s1_f0.txt", "s2.wav", "s2_f0.txt"])
    dialog = make_dialog(qtbot, tmp_path)
    kind, tier, columns = dialog.role_widgets[0]

    kind.setCurrentIndex(kind.findData("time_series"))

    assert asked == [0]  # asked how the file is read as soon as it is time series
    assert (tier.isEnabled(), columns.isEnabled()) == (False, True)

    columns.click()

    assert asked == [0, 0]

    kind.setCurrentIndex(kind.findData("other"))

    assert asked == [0, 0]  # nothing to ask about other files
    assert not columns.isEnabled()


def test_talker_template_typed_by_the_user_names_the_talkers(
    qtbot: QtBot, tmp_path: Path
):
    make_tree(tmp_path, ["north/ab_01.wav", "south/cd_02.wav"])
    dialog = make_dialog(qtbot, tmp_path)
    dialog.view_model.set_level_field(1, "region")
    dialog.view_model.set_filename_template("{name:2}_{num:d}")

    qtbot.keyClicks(dialog.talker_template_edit, "{region}_{name}_{num}")

    assert "{region}" in dialog.variables_label.text()
    assert dialog.talker_template_status.text() == ""
    talkers = {
        dialog.preview_table.item(row, 1).text()
        for row in range(dialog.preview_table.rowCount())
    }
    assert talkers == {"north_ab_01", "south_cd_02"}


def test_talker_template_naming_an_unknown_variable_shows_why_and_disables_import(
    qtbot: QtBot, tmp_path: Path
):
    talker_tree(tmp_path)
    dialog = make_dialog(qtbot, tmp_path)

    qtbot.keyClicks(dialog.talker_template_edit, "{nothing}")

    assert "{nothing}" in dialog.talker_template_status.text()
    assert dialog.import_button is not None
    assert dialog.import_button.isEnabled() is False


def test_folder_level_template_is_applied(qtbot: QtBot, tmp_path: Path):
    make_tree(tmp_path, ["se0-ag2/a.wav"])
    dialog = make_dialog(qtbot, tmp_path)
    edits = dialog.levels_group.findChildren(type(dialog.template_edit))
    split = next(e for e in edits if e.placeholderText().startswith("e.g."))

    split.setText("{session}-{age}")
    split.editingFinished.emit()

    assert {"session", "age"} <= set(dialog.state.preview_headers)

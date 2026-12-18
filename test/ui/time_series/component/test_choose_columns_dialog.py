from pytestqt.qtbot import QtBot

from ui.time_series.component.choose_columns_dialog import ChooseColumnsDialog


def test_the_dialog_checks_the_columns_shown_and_gives_those_checked(qtbot: QtBot):
    dialog = ChooseColumnsDialog("phon.get_f0", ["f0", "rms", "HNR"], ["f0"])
    qtbot.addWidget(dialog)

    assert [box.isChecked() for box in dialog.checkboxes] == [True, False, False]

    dialog.checkboxes[2].setChecked(True)

    assert dialog.chosen() == ["f0", "HNR"]

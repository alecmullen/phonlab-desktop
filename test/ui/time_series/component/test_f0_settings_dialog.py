from pytestqt.qtbot import QtBot

from ui.time_series.component.f0_settings_dialog import F0SettingsDialog
from ui.time_series.state.time_series_state import TimeSeriesSourceState


def test_the_dialog_starts_from_the_source_and_gives_its_settings(qtbot: QtBot):
    source = TimeSeriesSourceState("get_f0", f0_min=75, f0_max=300, step=0.01)
    dialog = F0SettingsDialog(source)
    qtbot.addWidget(dialog)

    assert dialog.min_spin.value() == 75
    assert dialog.step_spin.value() == 10.0
    assert not dialog.threshold_spin.isEnabled()

    dialog.max_spin.setValue(250)
    dialog.step_spin.setValue(2.5)
    dialog.voiced_check.setChecked(True)
    dialog.threshold_spin.setValue(0.6)

    assert dialog.threshold_spin.isEnabled()
    assert dialog.chosen() == TimeSeriesSourceState(
        "get_f0",
        f0_min=75,
        f0_max=250,
        step=0.0025,
        voiced_only=True,
        voicing_threshold=0.6,
    )


def test_a_reversed_pitch_range_is_put_right(qtbot: QtBot):
    dialog = F0SettingsDialog(TimeSeriesSourceState("get_f0"))
    qtbot.addWidget(dialog)

    dialog.min_spin.setValue(300)
    dialog.max_spin.setValue(80)

    chosen = dialog.chosen()
    assert (chosen.f0_min, chosen.f0_max) == (80, 300)

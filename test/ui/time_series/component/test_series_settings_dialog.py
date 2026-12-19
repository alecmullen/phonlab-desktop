from pytestqt.qtbot import QtBot

from ui.time_series.component.series_settings_dialog import SeriesSettingsDialog
from ui.time_series.state.time_series_state import (
    SeriesSettingState,
    TimeSeriesSourceState,
)
from ui.time_series.time_series_view_model import TimeSeriesViewModel

SETTINGS = (
    SeriesSettingState("order", "Order", 12, 2, 40),
    SeriesSettingState("length", "Window", 0.04, 0.01, 0.1, "ms", 1000, 1),
    SeriesSettingState("norm", "Normalize", True),
)


def test_each_setting_gets_a_widget_of_its_kind_and_units(qtbot: QtBot):
    source = TimeSeriesSourceState("fake", settings={"order": 18, "norm": False})
    dialog = SeriesSettingsDialog(source, SETTINGS)
    qtbot.addWidget(dialog)

    order, length, norm = (dialog.widgets[s.name] for s in SETTINGS)
    assert (order.value(), order.maximum()) == (18, 40)
    assert (length.value(), length.suffix()) == (40.0, " ms")  # the default
    assert not norm.isChecked()
    assert dialog.windowTitle() == "phon.fake settings"


def test_the_settings_chosen_are_in_their_own_units(qtbot: QtBot):
    dialog = SeriesSettingsDialog(TimeSeriesSourceState("fake"), SETTINGS)
    qtbot.addWidget(dialog)
    dialog.widgets["order"].setValue(20)
    dialog.widgets["length"].setValue(25.5)
    dialog.voiced_check.setChecked(True)
    dialog.threshold_spin.setValue(0.6)

    assert dialog.threshold_spin.isEnabled()
    assert dialog.chosen() == TimeSeriesSourceState(
        "fake",
        settings={"order": 20, "length": 0.0255, "norm": True},
        voiced_only=True,
        voicing_threshold=0.6,
    )


def test_get_f0s_dialog_offers_its_pitch_range_and_step(qtbot: QtBot):
    settings = TimeSeriesViewModel.function_settings("get_f0")
    dialog = SeriesSettingsDialog(TimeSeriesSourceState("get_f0"), settings)
    qtbot.addWidget(dialog)

    assert list(dialog.widgets) == ["f0_min", "f0_max", "step"]
    assert dialog.widgets["step"].value() == 5.0  # ms
    assert not dialog.threshold_spin.isEnabled()

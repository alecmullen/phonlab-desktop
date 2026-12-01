from dataclasses import replace

import numpy as np
import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QWidget
from pytestqt.qtbot import QtBot

from ui.base.state import State
from ui.spectral_slice.spectral_slice_view_model import SpectralSliceViewModel
from ui.spectral_slice.spectral_slice_window import SpectralSliceWindow
from ui.spectral_slice.state.spectral_slice_state import SpectralSliceState
from ui.spectrogram.state.spectrogram_settings import SpectrogramSettingsState


@pytest.fixture
def window(qtbot: QtBot) -> SpectralSliceWindow:
    window = SpectralSliceWindow(SpectralSliceViewModel())
    qtbot.addWidget(window)
    window.adjustSize()
    window.show()
    qtbot.waitExposed(window)
    return window


def make_slice(**overrides: object) -> SpectralSliceState:
    fields = {
        "f": np.array([0.0, 4000.0]),
        "level": np.array([-20.0, -40.0]),
        "t": 1.2345,
        "level_min": -80.0,
        "level_max": -10.0,
        "is_showing": True,
    }
    return SpectralSliceState(**{**fields, **overrides})


def test_title_and_it_is_a_separate_window(window: SpectralSliceWindow):
    assert window.windowTitle() == "Spectral Slice"
    assert window.isWindow()
    assert window.windowFlags() & Qt.WindowType.Tool


def test_form_starts_with_the_view_models_settings(qtbot: QtBot):
    view_model = SpectralSliceViewModel()
    window = SpectralSliceWindow(view_model)
    qtbot.addWidget(window)

    assert window.settings_form.settings() == view_model.spectrogram_settings


# --------------------------- the figure ---------------------------


def test_slice_state_plots_the_spectrum_and_shows_the_time(window: SpectralSliceWindow):
    state = make_slice()

    window.on_state_change(state)

    x, y = window.plot.curve.getData()
    np.testing.assert_array_equal(x, state.f)
    np.testing.assert_array_equal(y, state.level)
    assert window.time_label.text() == "Time: 1.234 s"


def test_time_label_says_when_the_spectrum_is_at_the_mark(window: SpectralSliceWindow):
    window.on_state_change(make_slice(is_at_mark=True))

    assert window.time_label.text() == "Mark: 1.234 s"


def test_the_label_adds_the_cursor_frequency(window: SpectralSliceWindow):
    window.on_state_change(make_slice(cursor_frequency=2500.4))

    assert window.time_label.text() == "Time: 1.234 s, frequency: 2500 Hz"


def test_the_label_adds_the_frequency_to_the_mark(window: SpectralSliceWindow):
    window.on_state_change(make_slice(is_at_mark=True, cursor_frequency=900.0))

    assert window.time_label.text() == "Mark: 1.234 s, frequency: 900 Hz"


def test_the_cursor_line_is_drawn_for_the_slice_state(window: SpectralSliceWindow):
    window.on_state_change(make_slice(cursor_frequency=2000.0))

    assert window.plot.cursor_line.value() == pytest.approx(2000.0)


def test_empty_slice_state_clears_the_time(window: SpectralSliceWindow):
    window.on_state_change(make_slice())

    window.on_state_change(SpectralSliceState())

    assert window.time_label.text() == ""


def test_other_states_are_ignored(window: SpectralSliceWindow):
    window.on_state_change(State())

    assert window.time_label.text() == ""


# --------------------------- settings ---------------------------


def test_settings_state_updates_the_form(window: SpectralSliceWindow):
    settings = replace(SpectrogramSettingsState(), window_size=0.03)

    window.on_state_change(settings)

    assert window.settings_form.window_spin.value() == 30


def test_apply_sends_the_forms_settings_to_the_view_model(
    window: SpectralSliceWindow, monkeypatch: pytest.MonkeyPatch
):
    calls = []
    monkeypatch.setattr(window.view_model, "update_settings", calls.append)
    window.settings_form.window_spin.setValue(25)

    window.apply_button.click()

    assert len(calls) == 1
    assert calls[0].window_size == pytest.approx(0.025)


# --------------------------- placement and closing ---------------------------


def test_place_beside_puts_the_window_to_the_right(qtbot: QtBot):
    anchor = QWidget()
    qtbot.addWidget(anchor)
    anchor.resize(100, 100)
    anchor.move(20, 40)
    anchor.show()
    window = SpectralSliceWindow(SpectralSliceViewModel())
    qtbot.addWidget(window)

    window.place_beside(anchor)

    assert window.frameGeometry().left() >= anchor.frameGeometry().right()
    assert window.frameGeometry().top() == anchor.frameGeometry().top()


def test_closing_detaches_from_the_document(
    window: SpectralSliceWindow, monkeypatch: pytest.MonkeyPatch
):
    calls = []
    monkeypatch.setattr(window.view_model, "detach", lambda: calls.append(True))

    window.closeEvent(QCloseEvent())

    assert calls == [True]

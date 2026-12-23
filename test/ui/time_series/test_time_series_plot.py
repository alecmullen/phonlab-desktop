import numpy as np
import pytest
from PyQt6.QtCore import QPointF
from pytestqt.qtbot import QtBot
from support.view_models import make_time_series_view_model

from ui.time_series.component.f0_settings_dialog import F0SettingsDialog
from ui.time_series.state.time_series_state import (
    TimeSeriesSourceState,
    TimeSeriesState,
    TraceState,
)
from ui.time_series.time_series_plot import TimeSeriesPlot

GET_F0 = TimeSeriesSourceState("get_f0")
F0_STATE = TimeSeriesState(
    source=GET_F0,
    sec=np.array([0.0, 0.1, 0.2]),
    traces=(TraceState("f0", np.array([100.0, 110.0, 120.0])),),
)


def make_plot() -> TimeSeriesPlot:
    return TimeSeriesPlot(make_time_series_view_model())


def test_an_empty_pane_offers_to_choose_a_source(qtbot: QtBot):
    plot = make_plot()

    assert plot.choose_proxy.isVisible()
    assert plot.choose_button.text() == "Choose data source…"


def test_a_pane_with_a_source_draws_its_trace(qtbot: QtBot):
    plot = make_plot()

    plot.show_state(F0_STATE)

    assert not plot.choose_proxy.isVisible()
    x, y = plot.trace_curve.getData()
    assert x is not None and y is not None
    assert y.tolist() == [100.0, 110.0, 120.0]
    assert plot.getAxis("left").labelText == "f0"


def test_the_pane_says_while_it_is_computing(qtbot: QtBot):
    plot = make_plot()

    plot.show_state(TimeSeriesState(source=GET_F0, is_loading=True))

    assert plot.center_label.isVisible()
    assert "Computing phon.get_f0" in plot.center_label.text


def test_the_source_menu_offers_get_f0_and_multichannel_to_come(qtbot: QtBot):
    plot = make_plot()
    plot.show_state(F0_STATE)

    plot._fill_source_menu(plot.source_menu)

    actions = [a for a in plot.source_menu.actions() if not a.isSeparator()]
    assert [a.text() for a in actions] == [
        "phon.get_f0…",
        "Multichannel data (coming later)",
    ]
    assert actions[0].isChecked()
    assert not actions[1].isEnabled()


def test_the_pane_menu_has_choose_source_and_none_of_pyqtgraphs_items(
    qtbot: QtBot,
):
    plot = make_plot()

    texts = [a.text() for a in plot.getViewBox().menu.actions()]

    assert texts == ["Choose source"]


def test_choosing_get_f0_starts_from_the_settings_in_use(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
):
    plot = make_plot()
    current = TimeSeriesSourceState("get_f0", f0_min=75)
    plot.show_state(TimeSeriesState(source=current))
    started_from = []
    chosen = []
    monkeypatch.setattr(
        F0SettingsDialog,
        "get_settings",
        staticmethod(lambda source: started_from.append(source) or source),
    )
    monkeypatch.setattr(plot.view_model, "choose_source", chosen.append)

    plot.choose_function("get_f0")

    assert started_from == [current]
    assert chosen == [current]


def test_status_text_is_the_view_models(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch):
    plot = make_plot()
    monkeypatch.setattr(plot.view_model, "status_text", lambda t: f"f0 at {t}")

    assert plot.status_text(QPointF(0.5, 3.0)) == "f0 at 0.5"

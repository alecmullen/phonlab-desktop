from pytestqt.qtbot import QtBot
from support.view_models import make_time_series_view_model

from ui.time_series.state.time_series_state import (
    TimeSeriesSourceState,
    TimeSeriesState,
)
from ui.time_series.time_series_plot import TimeSeriesPlot


def test_an_empty_pane_offers_to_choose_a_source(qtbot: QtBot):
    plot = TimeSeriesPlot(make_time_series_view_model())

    assert plot.choose_proxy.isVisible()
    assert plot.choose_button.text() == "Choose data source…"


def test_a_pane_with_a_source_hides_the_button(qtbot: QtBot):
    view_model = make_time_series_view_model()
    plot = TimeSeriesPlot(view_model)

    view_model.state_changed.emit(
        TimeSeriesState(source=TimeSeriesSourceState("get_f0"))
    )

    assert not plot.choose_proxy.isVisible()


def test_the_pane_menu_has_none_of_pyqtgraphs_own_items(qtbot: QtBot):
    plot = TimeSeriesPlot(make_time_series_view_model())

    assert plot.getViewBox().menu.actions() == []

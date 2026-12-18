from pytestqt.qtbot import QtBot

from ui.time_series.state.time_series_state import TimeSeriesState
from ui.time_series.time_series_plot import TimeSeriesPlot
from ui.time_series.time_series_view_model import TimeSeriesViewModel


def test_an_empty_pane_offers_to_choose_a_source(qtbot: QtBot):
    plot = TimeSeriesPlot(TimeSeriesViewModel())

    assert plot.choose_proxy.isVisible()
    assert plot.choose_button.text() == "Choose data source…"


def test_a_pane_with_a_source_hides_the_button(qtbot: QtBot):
    view_model = TimeSeriesViewModel()
    plot = TimeSeriesPlot(view_model)

    view_model.state_changed.emit(TimeSeriesState(source="phon.get_f0"))

    assert not plot.choose_proxy.isVisible()


def test_the_pane_menu_has_none_of_pyqtgraphs_own_items(qtbot: QtBot):
    plot = TimeSeriesPlot(TimeSeriesViewModel())

    assert plot.getViewBox().menu.actions() == []

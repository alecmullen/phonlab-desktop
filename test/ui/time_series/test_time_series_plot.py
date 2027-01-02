from pathlib import Path

import numpy as np
import pyqtgraph as pg
import pytest
from PyQt6.QtCore import QPointF
from PyQt6.QtWidgets import QFileDialog
from pytestqt.qtbot import QtBot
from support.view_models import make_time_series_view_model

from ui.time_series.component.choose_columns_dialog import ChooseColumnsDialog
from ui.time_series.component.series_settings_dialog import SeriesSettingsDialog
from ui.time_series.state.time_series_state import (
    TimeSeriesFileState,
    TimeSeriesSourceState,
    TimeSeriesState,
    TraceState,
)
from ui.time_series.time_series_plot import TimeSeriesPlot, nice_ticks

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
    [curve] = plot.trace_curves
    x, y = curve.getData()
    assert x is not None and y is not None
    assert y.tolist() == [100.0, 110.0, 120.0]
    assert plot.getAxis("left").labelText == "f0"


def test_the_pane_says_while_it_is_computing(qtbot: QtBot):
    plot = make_plot()

    plot.show_state(TimeSeriesState(source=GET_F0, is_loading=True))

    assert plot.center_label.isVisible()
    assert "Computing phon.get_f0" in plot.center_label.text


def test_the_source_menu_offers_functions_files_and_multichannel_to_come(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
):
    plot = make_plot()
    monkeypatch.setattr(
        plot.view_model,
        "data_files",
        lambda: [TimeSeriesFileState("f0_txt", "/p/s1_f0.txt")],
    )
    plot.show_state(F0_STATE)

    plot._fill_source_menu(plot.source_menu)

    actions = [a for a in plot.source_menu.actions() if not a.isSeparator()]
    assert [a.text() for a in actions] == [
        "phon.get_f0…",
        "phon.CPP…",
        "f0_txt: s1_f0.txt",
        "From file…",
        "Multichannel data (coming later)",
    ]
    assert [a.isChecked() for a in actions[:3]] == [True, False, False]
    assert not actions[4].isEnabled()

    actions[2].trigger()

    assert plot.view_model.state.source == TimeSeriesSourceState(
        "f0_txt", "/p/s1_f0.txt"
    )


def test_from_file_reads_the_file_chosen(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    path = tmp_path / "track.csv"
    path.write_text("time,pitch\n0.0,100\n0.1,110\n")
    plot = make_plot()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))

    plot.open_file()

    assert plot.view_model.state.source == TimeSeriesSourceState("", str(path))
    [curve] = plot.trace_curves
    _, y = curve.getData()
    assert y is not None and y.tolist() == [100.0, 110.0]


def test_the_pane_menu_has_its_own_items_and_none_of_pyqtgraphs(qtbot: QtBot):
    plot = make_plot()

    actions = plot.getViewBox().menu.actions()

    assert actions == [
        plot.source_menu.menuAction(),
        plot.choose_data_action,
        plot.voiced_action,
        plot.export_action,
    ]
    assert not plot.choose_data_action.isEnabled()  # nothing to choose from yet


def test_choosing_get_f0_starts_from_the_settings_in_use(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
):
    plot = make_plot()
    current = TimeSeriesSourceState("get_f0", settings={"f0_min": 75})
    plot.show_state(TimeSeriesState(source=current))
    started_from = []
    chosen = []
    monkeypatch.setattr(
        SeriesSettingsDialog,
        "get_settings",
        staticmethod(lambda source, settings: started_from.append(source) or source),
    )
    monkeypatch.setattr(plot.view_model, "choose_source", chosen.append)

    plot.choose_function("get_f0")

    assert started_from == [current]
    assert chosen == [current]


def test_status_text_is_the_view_models(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch):
    plot = make_plot()
    monkeypatch.setattr(plot.view_model, "status_text", lambda t: f"f0 at {t}")

    assert plot.status_text(QPointF(0.5, 3.0)) == "f0 at 0.5"


THREE_TRACES = TimeSeriesState(
    source=GET_F0,
    sec=np.array([0.0, 0.1, 0.2]),
    available=("f0", "rms", "c", "HNR"),
    traces=(
        TraceState("f0", np.array([100.0, 110.0, 120.0])),
        TraceState("rms", np.array([0.1, 0.5, 0.9])),
        TraceState("HNR", np.array([5.0, 10.0, 15.0])),
    ),
)


def shown_plot(qtbot: QtBot, state: TimeSeriesState) -> TimeSeriesPlot:
    plot = make_plot()
    layout = pg.GraphicsLayoutWidget()
    layout.addItem(plot)
    layout.resize(400, 300)
    layout.show()
    qtbot.addWidget(layout)
    qtbot.waitExposed(layout)
    plot.show_state(state)
    plot.test_layout = layout  # kept alive as long as the plot
    return plot


def scene_point_in_band(plot: TimeSeriesPlot, i: int) -> QPointF:
    bottom, height = plot.bands[i]
    return plot.getViewBox().mapViewToScene(QPointF(0.1, bottom + height / 2))


def alphas(plot: TimeSeriesPlot) -> list[float]:
    return [round(c.opts["pen"].color().alphaF(), 2) for c in plot.trace_curves]


def test_several_traces_share_the_pane_in_equal_bands_top_down(qtbot: QtBot):
    plot = shown_plot(qtbot, THREE_TRACES)

    assert len(plot.trace_curves) == 3
    assert [label.toPlainText() for label in plot.name_labels] == ["f0", "rms", "HNR"]
    assert [round(h, 3) for _, h in plot.bands] == [0.333] * 3
    assert plot.bands[0][0] > plot.bands[1][0] > plot.bands[2][0]
    assert alphas(plot) == [1.0, 1.0, 1.0]
    for curve, (bottom, height) in zip(plot.trace_curves, plot.bands):
        _, y = curve.getData()
        assert y is not None
        assert bottom <= y.min() and y.max() <= bottom + height


def test_the_trace_under_the_mouse_is_widened_and_the_others_fade(qtbot: QtBot):
    plot = shown_plot(qtbot, THREE_TRACES)

    plot.on_mouse_moved(scene_point_in_band(plot, 1))

    assert plot.hovered == 1
    heights = [h for _, h in plot.bands]
    assert heights[1] == pytest.approx(3 * heights[0])
    assert alphas(plot) == [0.5, 1.0, 0.5]
    assert plot.getAxis("left").labelText == "rms"


def test_moving_off_the_traces_shows_them_all_alike_again(qtbot: QtBot):
    plot = shown_plot(qtbot, THREE_TRACES)
    plot.on_mouse_moved(scene_point_in_band(plot, 1))

    plot.on_mouse_moved(QPointF(-1000, -1000))

    assert plot.hovered is None
    assert alphas(plot) == [1.0, 1.0, 1.0]


def test_a_source_with_no_columns_chosen_says_how_to_choose(qtbot: QtBot):
    plot = make_plot()

    plot.show_state(TimeSeriesState(source=GET_F0, available=("f0",)))

    assert plot.choose_data_action.isEnabled()
    assert "Choose data" in plot.center_label.text


def test_choose_data_shows_the_dialog_and_gives_the_choice(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
):
    plot = make_plot()
    plot.show_state(THREE_TRACES)
    seen = []
    chosen = []

    def fake_exec(dialog: ChooseColumnsDialog) -> bool:
        seen.append([(b.text(), b.isChecked()) for b in dialog.checkboxes])
        dialog.checkboxes[1].setChecked(False)
        return True

    monkeypatch.setattr(ChooseColumnsDialog, "exec", fake_exec)
    monkeypatch.setattr(plot.view_model, "set_columns", chosen.append)

    plot.open_columns_dialog()

    assert seen == [[("f0", True), ("rms", True), ("c", False), ("HNR", True)]]
    assert chosen == [["f0", "HNR"]]


def test_nice_ticks_are_round_and_few():
    assert nice_ticks(63, 400) == [100.0, 200.0, 300.0, 400.0]
    assert nice_ticks(0.1, 0.9) == [0.2, 0.4, 0.6, 0.8]
    assert [f"{v:g}" for v in nice_ticks(-5, 50)][:2] == ["0", "20"]


def test_voiced_frames_only_shows_the_sources_setting(qtbot: QtBot):
    plot = make_plot()
    assert not plot.voiced_action.isEnabled()

    voiced = TimeSeriesSourceState("get_f0", voiced_only=True)
    plot.show_state(TimeSeriesState(source=voiced))

    assert plot.voiced_action.isEnabled()
    assert plot.voiced_action.isChecked()
    assert plot.voiced_action in plot.getViewBox().menu.actions()


def test_voiced_frames_only_measures_the_source_again(qtbot: QtBot):
    plot = make_plot()
    plot.view_model.choose_source(GET_F0)

    plot.voiced_action.trigger()

    source = plot.view_model.state.source
    assert source is not None and source.voiced_only
    assert plot.voiced_action.isChecked()


def test_export_starts_from_the_default_path_and_exports_there(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
):
    plot = make_plot()
    plot.show_state(THREE_TRACES)
    assert plot.export_action.isEnabled()
    offered = []
    exported = []

    def fake_dialog(parent, caption, directory, filter):  # noqa: ANN001, ANN202
        offered.append(directory)
        return "/out/chosen.csv", filter

    monkeypatch.setattr(QFileDialog, "getSaveFileName", fake_dialog)
    monkeypatch.setattr(plot.view_model, "default_export_path", lambda: "/d/a.csv")
    monkeypatch.setattr(plot.view_model, "export_csv", exported.append)

    plot.export_csv()

    assert offered == ["/d/a.csv"]
    assert exported == ["/out/chosen.csv"]

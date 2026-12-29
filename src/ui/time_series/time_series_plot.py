from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import QPointF, Qt, pyqtSlot
from PyQt6.QtGui import QAction, QColor, QCursor
from PyQt6.QtWidgets import (
    QFileDialog,
    QGraphicsProxyWidget,
    QMenu,
    QPushButton,
    QWidget,
)

from ui.base.state import State
from ui.common.context_menu_hint import ContextMenuHintAction
from ui.common.document_plot import DocumentPlot
from ui.time_series.component.choose_columns_dialog import ChooseColumnsDialog
from ui.time_series.component.series_settings_dialog import SeriesSettingsDialog
from ui.time_series.state.time_series_state import (
    TimeSeriesSourceState,
    TimeSeriesState,
    TraceState,
)
from ui.time_series.time_series_view_model import TimeSeriesViewModel

LABEL_TEXT_COLOR = "#808080"
TRACE_COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b"]
# The opacity of the other traces while the mouse is over one
DIM_ALPHA = 0.5
# How much taller than the others the band of the trace under the mouse is
HOVER_WEIGHT = 3.0
# The share of a band at its top and bottom that a trace leaves empty
BAND_MARGIN = 0.08


def value_range(values: np.ndarray) -> tuple[float, float]:
    """The range most of `values` fall in, never empty"""
    finite = values[np.isfinite(values)]
    if len(finite) == 0:
        return 0.0, 1.0
    lo, hi = np.percentile(finite, [1, 99])
    if hi <= lo:
        lo, hi = lo - 0.5, hi + 0.5
    return float(lo), float(hi)


def nice_ticks(lo: float, hi: float) -> list[float]:
    """Round values from `lo` to `hi`, no more than about four of them"""
    step = 10 ** np.floor(np.log10((hi - lo) / 3))
    for factor in (1, 2, 5, 10):
        if (hi - lo) / (step * factor) <= 4:
            step *= factor
            break
    first = np.ceil(lo / step) * step
    # Rounded, so that 0.6 is not 0.6000000000000001, and never -0
    return [round(float(v), 12) + 0.0 for v in np.arange(first, hi + step * 0.01, step)]


class TimeSeriesPlot(DocumentPlot):
    """A pane of time-series data. Until it has a source, it shows a button in the
    middle for choosing one; its context menu can choose another, and which of its
    columns to draw.

    One trace is drawn on its own scale. Several are stacked like a chart
    recorder, each in a band of its own; the one under the mouse gets a taller
    band and the axis, and the others fade."""

    def __init__(
        self,
        view_model: TimeSeriesViewModel,
        linked_plot: pg.PlotItem | None = None,
        is_bottom_plot: bool = False,
        parent: QWidget | None = None,
    ):
        super().__init__(parent, linked_plot, is_bottom_plot)
        self.view_model = view_model
        self.view_model.subscribe(self.on_state_change)
        self.state = TimeSeriesState()

        self.showGrid(x=True, y=False, alpha=0.3)
        self.getAxis("left").enableAutoSIPrefix(False)
        # Not `curves`, which pyqtgraph's PlotItem keeps for itself
        self.trace_curves: list[pg.PlotDataItem] = []
        self.name_labels: list[pg.TextItem] = []
        self.ranges: list[tuple[float, float]] = []
        # The bottom and height of each trace's band, top trace first
        self.bands: list[tuple[float, float]] = []
        self.hovered: int | None = None
        self.getViewBox().sigXRangeChanged.connect(self._place_labels)

        self.choose_button = QPushButton(self.tr("Choose data source…"))
        self.choose_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.choose_button.clicked.connect(self.show_source_menu)
        self.choose_proxy = QGraphicsProxyWidget(self)
        self.choose_proxy.setWidget(self.choose_button)
        self.choose_proxy.setZValue(100)
        self.getViewBox().sigResized.connect(self._reposition_button)

        # Says what the pane is doing when it has nothing to draw
        self.center_label = pg.LabelItem("", size="14pt", color=LABEL_TEXT_COLOR)
        self.center_label.setParentItem(self.getViewBox())
        self.center_label.anchor(itemPos=(0.5, 0.5), parentPos=(0.5, 0.5))

        # The pane's own actions, then the document's shared ones; not pyqtgraph's
        menu = self.getViewBox().menu
        menu.clear()
        self.source_menu = QMenu(self.tr("Choose source"), menu)
        self.source_menu.aboutToShow.connect(
            lambda: self._fill_source_menu(self.source_menu)
        )
        menu.addMenu(self.source_menu)
        self.choose_data_action = ContextMenuHintAction(
            self.tr("Choose data…"), parent=self
        )
        self.choose_data_action.triggered.connect(self.open_columns_dialog)
        menu.addAction(self.choose_data_action)
        self.voiced_action = ContextMenuHintAction(
            self.tr("Voiced frames only"), parent=self
        )
        self.voiced_action.setCheckable(True)
        self.voiced_action.setToolTip(
            self.tr("Blank the frames that phon.VAD() finds voiceless")
        )
        self.voiced_action.triggered.connect(self.view_model.set_voiced_only)
        menu.addAction(self.voiced_action)
        self.export_action = ContextMenuHintAction(self.tr("Export CSV…"), parent=self)
        self.export_action.triggered.connect(self.export_csv)
        menu.addAction(self.export_action)
        self.ctrlMenu.menuAction().setVisible(False)

        self.show_state(self.view_model.state)

    # ----- choosing a source -----

    def _fill_source_menu(self, menu: QMenu):
        menu.clear()
        current = self.state.source
        for name in self.view_model.function_names():
            action = QAction(f"phon.{name}…", menu)
            action.setCheckable(True)
            action.setChecked(
                current is not None and not current.is_file and current.name == name
            )
            action.triggered.connect(lambda _=False, n=name: self.choose_function(n))
            menu.addAction(action)
        menu.addSeparator()
        # The recording's own files of data, then any file
        for file in self.view_model.data_files():
            action = QAction(f"{file.kind}: {Path(file.path).name}", menu)
            action.setCheckable(True)
            action.setChecked(current is not None and current.path == file.path)
            action.triggered.connect(
                lambda _=False, f=file: self.view_model.choose_source(
                    TimeSeriesSourceState(f.kind, f.path)
                )
            )
            menu.addAction(action)
        from_file = QAction(self.tr("From file…"), menu)
        from_file.triggered.connect(self.open_file)
        menu.addAction(from_file)
        menu.addSeparator()
        multichannel = QAction(self.tr("Multichannel data (coming later)"), menu)
        multichannel.setEnabled(False)
        menu.addAction(multichannel)

    @pyqtSlot()
    def show_source_menu(self):
        menu = QMenu(self.choose_button)
        self._fill_source_menu(menu)
        menu.exec(QCursor.pos())

    def choose_function(self, name: str):
        """Ask for the function's settings, starting from those in use"""
        current = self.state.source
        start = (
            current
            if current is not None and not current.is_file and current.name == name
            else TimeSeriesSourceState(name)
        )
        source = SeriesSettingsDialog.get_settings(
            start, self.view_model.function_settings(name)
        )
        if source is not None:
            self.view_model.choose_source(source)

    @pyqtSlot()
    def open_file(self):
        """Choose any file of time-series data; how it reads is worked out from it"""
        audio_path = self.view_model.audio_path
        path, _ = QFileDialog.getOpenFileName(
            None,
            self.tr("Open time-series data"),
            str(Path(audio_path).parent) if audio_path else "",
            self.tr("Data files (*.csv *.txt *.tsv *.dat);;All files (*)"),
        )
        if path:
            self.view_model.choose_source(TimeSeriesSourceState("", path))

    @pyqtSlot()
    def open_columns_dialog(self):
        if self.state.source is None:
            return
        dialog = ChooseColumnsDialog(
            self.state.source.label,
            list(self.state.available),
            [trace.name for trace in self.state.traces],
        )
        if dialog.exec():
            self.view_model.set_columns(dialog.chosen())

    @pyqtSlot()
    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            None,
            self.tr("Export time-series data"),
            self.view_model.default_export_path(),
            self.tr("CSV files (*.csv)"),
        )
        if path:
            self.view_model.export_csv(path)

    # ----- drawing -----

    @pyqtSlot(object)
    def on_state_change(self, model: State):
        if isinstance(model, TimeSeriesState):
            self.show_state(model)

    def show_state(self, state: TimeSeriesState):
        self.state = state
        self.choose_proxy.setVisible(state.source is None)
        self.choose_data_action.setEnabled(bool(state.available))
        self.export_action.setEnabled(bool(state.available) and not state.is_loading)
        # setChecked() sends `toggled` but not `triggered`, so this asks nothing
        self.voiced_action.setEnabled(state.source is not None)
        self.voiced_action.setChecked(
            state.source is not None and state.source.voiced_only
        )

        if state.source is not None and state.is_loading:
            message = self.tr("Computing {}…").format(state.source.label)
        elif state.error:
            message = self.tr("Could not get data: {}").format(state.error)
        elif state.source is not None and not state.traces:
            message = self.tr("No data chosen (right-click › Choose data…)")
        else:
            message = ""
        self.center_label.setText(message)
        self.center_label.setVisible(bool(message))

        self._draw_traces(() if state.is_loading else state.traces)

    def _draw_traces(self, traces: tuple[TraceState, ...]):
        for item in [*self.trace_curves, *self.name_labels]:
            self.removeItem(item)
        self.trace_curves, self.name_labels = [], []
        self.ranges = [value_range(trace.values) for trace in traces]
        self.hovered = None

        for i, trace in enumerate(traces):
            curve = pg.PlotDataItem(connect="finite")
            curve.setClipToView(True)
            curve.setDownsampling(auto=True, method="peak")
            self.addItem(curve)
            self.trace_curves.append(curve)
            if len(traces) > 1:
                label = pg.TextItem(trace.name, anchor=(0, 0))
                self.addItem(label, ignoreBounds=True)
                self.name_labels.append(label)
        self._layout_traces()

    def _layout_traces(self):
        """Draw each trace in its band, the one under the mouse widened"""
        traces: tuple[TraceState, ...] = (
            () if self.state.is_loading else self.state.traces
        )
        axis = self.getAxis("left")
        n = len(traces)
        if n <= 1:
            axis.setTicks(None)
            self.bands = []
            if n == 0:
                self.setLabel("left", "")
                return
            lo, hi = self.ranges[0]
            pad = (hi - lo) * 0.1
            self.trace_curves[0].setData(self.state.sec, traces[0].values)
            self.trace_curves[0].setPen(pg.mkPen(TRACE_COLORS[0], width=1.5))
            self.setLabel("left", traces[0].name)
            self.getViewBox().setYRange(lo - pad, hi + pad, padding=0)
            return

        weights = [HOVER_WEIGHT if i == self.hovered else 1.0 for i in range(n)]
        top = 1.0
        self.bands = []
        for weight in weights:
            height = weight / sum(weights)
            self.bands.append((top - height, height))
            top -= height

        ticks: list[tuple[float, str]] = []
        for i, trace in enumerate(traces):
            to_band = self._band_scale(i)
            color = QColor(TRACE_COLORS[i % len(TRACE_COLORS)])
            dimmed = self.hovered is not None and i != self.hovered
            color.setAlphaF(DIM_ALPHA if dimmed else 1.0)
            bottom, height = self.bands[i]
            # Keep each trace inside its own band
            y = np.clip(to_band(trace.values), bottom, bottom + height)
            self.trace_curves[i].setData(self.state.sec, y)
            self.trace_curves[i].setPen(
                pg.mkPen(color, width=2 if i == self.hovered else 1.5)
            )
            self.trace_curves[i].setZValue(5 if i == self.hovered else 1)
            self.name_labels[i].setColor(color)
            if i == self.hovered:
                lo, hi = self.ranges[i]
                ticks = [
                    (float(to_band(np.array(v))), f"{v:g}") for v in nice_ticks(lo, hi)
                ]

        axis.setTicks([ticks, []])
        self.setLabel(
            "left", traces[self.hovered].name if self.hovered is not None else ""
        )
        self.getViewBox().setYRange(0, 1, padding=0)
        self._place_labels()

    def _band_scale(self, i: int):  # noqa: ANN202 - a function of arrays
        """Maps trace `i`'s values to heights in its band"""
        bottom, height = self.bands[i]
        lo, hi = self.ranges[i]
        inner = height * (1 - 2 * BAND_MARGIN)
        return lambda v: bottom + height * BAND_MARGIN + (v - lo) / (hi - lo) * inner

    def _place_labels(self):
        """Keep each trace's name at the left edge of the view, atop its band"""
        left = self.getViewBox().viewRange()[0][0]
        for label, (bottom, height) in zip(self.name_labels, self.bands):
            label.setPos(left, bottom + height)

    @pyqtSlot(object)
    def on_mouse_moved(self, pos: QPointF):
        super().on_mouse_moved(pos)
        if len(self.trace_curves) < 2:
            return
        hovered = None
        if self.getViewBox().sceneBoundingRect().contains(pos):
            y = self.getViewBox().mapSceneToView(pos).y()
            hovered = next(
                (
                    i
                    for i, (bottom, height) in enumerate(self.bands)
                    if bottom <= y <= bottom + height
                ),
                None,
            )
        if hovered != self.hovered:
            self.hovered = hovered
            self._layout_traces()

    def _reposition_button(self):
        """Keep the button in the middle of the plot"""
        center = self.mapFromScene(self.getViewBox().sceneBoundingRect().center())
        size = self.choose_proxy.size()
        self.choose_proxy.setPos(
            center.x() - size.width() / 2, center.y() - size.height() / 2
        )

    def status_text(self, view_point: QPointF) -> str:
        return self.view_model.status_text(view_point.x())

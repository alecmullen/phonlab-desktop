import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import QPointF, Qt, pyqtSlot
from PyQt6.QtGui import QAction, QCursor
from PyQt6.QtWidgets import QGraphicsProxyWidget, QMenu, QPushButton, QWidget

from ui.base.state import State
from ui.common.document_plot import DocumentPlot
from ui.time_series.component.f0_settings_dialog import F0SettingsDialog
from ui.time_series.state.time_series_state import (
    TimeSeriesSourceState,
    TimeSeriesState,
)
from ui.time_series.time_series_view_model import TimeSeriesViewModel

TRACE_COLOR = "#1f77b4"
LABEL_TEXT_COLOR = "#808080"


def value_range(values: np.ndarray) -> tuple[float, float]:
    """The range most of `values` fall in, never empty"""
    finite = values[np.isfinite(values)]
    if len(finite) == 0:
        return 0.0, 1.0
    lo, hi = np.percentile(finite, [1, 99])
    if hi <= lo:
        lo, hi = lo - 0.5, hi + 0.5
    return float(lo), float(hi)


class TimeSeriesPlot(DocumentPlot):
    """A pane of time-series data. Until it has a source, it shows a button in the
    middle for choosing one; its context menu can choose another."""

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
        self.trace_curve = pg.PlotDataItem(connect="finite")
        self.trace_curve.setPen(pg.mkPen(TRACE_COLOR, width=1.5))
        self.trace_curve.setClipToView(True)
        self.trace_curve.setDownsampling(auto=True, method="peak")
        self.addItem(self.trace_curve)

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
        self.ctrlMenu.menuAction().setVisible(False)

        self.show_state(self.view_model.state)

    # ----- choosing a source -----

    def _fill_source_menu(self, menu: QMenu):
        menu.clear()
        current = self.state.source
        for name in self.view_model.function_names():
            action = QAction(f"phon.{name}…", menu)
            action.setCheckable(True)
            action.setChecked(current is not None and current.name == name)
            action.triggered.connect(lambda _=False, n=name: self.choose_function(n))
            menu.addAction(action)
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
            if current is not None and current.name == name
            else TimeSeriesSourceState(name)
        )
        source = F0SettingsDialog.get_settings(start)
        if source is not None:
            self.view_model.choose_source(source)

    # ----- drawing -----

    @pyqtSlot(object)
    def on_state_change(self, model: State):
        if isinstance(model, TimeSeriesState):
            self.show_state(model)

    def show_state(self, state: TimeSeriesState):
        self.state = state
        self.choose_proxy.setVisible(state.source is None)

        if state.source is not None and state.is_loading:
            message = self.tr("Computing {}…").format(state.source.label)
        elif state.error:
            message = self.tr("Could not get data: {}").format(state.error)
        else:
            message = ""
        self.center_label.setText(message)
        self.center_label.setVisible(bool(message))

        trace = state.traces[0] if state.traces and not state.is_loading else None
        if trace is None:
            self.trace_curve.setData([], [])
            self.setLabel("left", "")
            return
        self.trace_curve.setData(state.sec, trace.values)
        self.setLabel("left", trace.name)
        lo, hi = value_range(trace.values)
        pad = (hi - lo) * 0.1
        self.getViewBox().setYRange(lo - pad, hi + pad, padding=0)

    def _reposition_button(self):
        """Keep the button in the middle of the plot"""
        center = self.mapFromScene(self.getViewBox().sceneBoundingRect().center())
        size = self.choose_proxy.size()
        self.choose_proxy.setPos(
            center.x() - size.width() / 2, center.y() - size.height() / 2
        )

    def status_text(self, view_point: QPointF) -> str:
        return self.view_model.status_text(view_point.x())

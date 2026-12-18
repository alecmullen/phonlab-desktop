import pyqtgraph as pg
from PyQt6.QtCore import Qt, pyqtSlot
from PyQt6.QtWidgets import QGraphicsProxyWidget, QPushButton, QWidget

from ui.base.state import State
from ui.common.document_plot import DocumentPlot
from ui.time_series.state.time_series_state import TimeSeriesState
from ui.time_series.time_series_view_model import TimeSeriesViewModel


class TimeSeriesPlot(DocumentPlot):
    """A pane of time-series data. Until it has a source, it shows a button in the
    middle for choosing one."""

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

        self.showGrid(x=True, y=False, alpha=0.3)
        self.getAxis("left").setStyle(showValues=False)

        # Choosing a source comes in a later change
        self.choose_button = QPushButton(self.tr("Choose data source…"))
        self.choose_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.choose_button.setEnabled(False)
        self.choose_proxy = QGraphicsProxyWidget(self)
        self.choose_proxy.setWidget(self.choose_button)
        self.choose_proxy.setZValue(100)
        self.getViewBox().sigResized.connect(self._reposition_button)

        # Only the document's shared actions, not pyqtgraph's own
        self.getViewBox().menu.clear()
        self.ctrlMenu.menuAction().setVisible(False)

        self.show_state(self.view_model.state)

    @pyqtSlot(object)
    def on_state_change(self, model: State):
        if isinstance(model, TimeSeriesState):
            self.show_state(model)

    def show_state(self, state: TimeSeriesState):
        self.choose_proxy.setVisible(state.source is None)

    def _reposition_button(self):
        """Keep the button in the middle of the plot"""
        center = self.mapFromScene(self.getViewBox().sceneBoundingRect().center())
        size = self.choose_proxy.size()
        self.choose_proxy.setPos(
            center.x() - size.width() / 2, center.y() - size.height() / 2
        )

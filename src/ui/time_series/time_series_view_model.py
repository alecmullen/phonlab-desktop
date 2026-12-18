from ui.base.view_model import ViewModel
from ui.time_series.state.time_series_state import TimeSeriesState


class TimeSeriesViewModel(ViewModel):
    """The data of one time-series pane. Until a source is chosen, the pane is
    empty."""

    def __init__(self):
        super().__init__()
        self.state = TimeSeriesState()

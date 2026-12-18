from dataclasses import replace

import numpy as np
from PyQt6.QtCore import pyqtSlot

from core.time_series.compute_time_series import ComputeTimeSeries
from core.time_series.entity.time_series import TimeSeries
from core.time_series.time_series_functions import (
    DEFAULT_COLUMNS,
    TIME_SERIES_FUNCTIONS,
)
from ui.base.view_model import ViewModel
from ui.time_series.state.time_series_state import (
    TimeSeriesSourceState,
    TimeSeriesState,
    to_time_series_options,
    to_time_series_state,
)

COMPUTE_KEY = "compute_time_series"


class TimeSeriesViewModel(ViewModel):
    """The data of one time-series pane: where it comes from, and the audio a
    phonlab function is run on. Until a source is chosen, the pane is empty."""

    def __init__(self, compute_time_series: ComputeTimeSeries):
        super().__init__()
        self.compute_time_series_use_case = compute_time_series
        self.state = TimeSeriesState()
        self.series = TimeSeries()
        self.shown: list[str] = []
        self.x: np.ndarray | None = None
        self.fs = 0

    @staticmethod
    def function_names() -> list[str]:
        return list(TIME_SERIES_FUNCTIONS)

    def _emit(self, state: TimeSeriesState):
        self.state = state
        self.state_changed.emit(state)

    def set_audio(self, x: np.ndarray, fs: int):
        """The audio phonlab functions run on. The source is measured again when
        the audio changes (an edit makes a new array)."""
        if x is self.x and fs == self.fs:
            return
        self.x, self.fs = x, fs
        if self.state.source is not None:
            self._compute(self.state.source)

    def choose_source(self, source: TimeSeriesSourceState):
        self._compute(source)

    def _compute(self, source: TimeSeriesSourceState):
        self._emit(TimeSeriesState(source=source, is_loading=True))
        if self.x is None:
            return  # measured once the audio comes (set_audio)
        task = self.compute_time_series_use_case(
            source.name, self.x, self.fs, to_time_series_options(source)
        )

        @pyqtSlot(object)
        def on_success(series: TimeSeries):
            self._set_series(source, series)

        @pyqtSlot(object)
        def on_error(error: Exception):
            self._emit(TimeSeriesState(source=source, error=str(error)))

        self.launch_task(COMPUTE_KEY, task, on_success, on_error, replace_pending=True)

    def _set_series(self, source: TimeSeriesSourceState, series: TimeSeries):
        if source != self.state.source:
            return  # another source was chosen meanwhile
        self.series = series
        if not (self.shown and set(self.shown) <= set(series.names)):
            # A new kind of data: show its default columns. The same kind measured
            # again (new settings or audio) keeps the columns chosen.
            defaults = DEFAULT_COLUMNS.get(source.name, series.names[:1])
            self.shown = [name for name in defaults if name in series.columns]
        self._emit(to_time_series_state(source, series, self.shown))

    def set_voiced_only(self, voiced_only: bool):
        """Blank the frames phon.VAD() finds voiceless, or stop blanking them, by
        measuring again"""
        source = self.state.source
        if source is None or source.voiced_only == voiced_only:
            return
        self._compute(replace(source, voiced_only=voiced_only))

    def set_columns(self, names: list[str]):
        """Show the columns `names`, in the source's order"""
        source = self.state.source
        if source is None or self.state.is_loading:
            return
        self.shown = [name for name in self.series.names if name in names]
        self._emit(to_time_series_state(source, self.series, self.shown))

    def status_text(self, t: float) -> str:
        """The value of each column shown at time `t`, for the status bar"""
        if self.state.is_loading:
            return ""
        values = self.series.values_at(t)
        if values is None:
            return ""
        return ", ".join(f"{name}: {values[name]:.4g}" for name in self.shown)

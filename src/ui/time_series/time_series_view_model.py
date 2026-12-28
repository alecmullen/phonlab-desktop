from dataclasses import replace
from pathlib import Path

import numpy as np
from PyQt6.QtCore import pyqtSlot

from core.time_series.compute_time_series import ComputeTimeSeries
from core.time_series.entity.time_series import TimeSeries
from core.time_series.time_series_functions import (
    DEFAULT_COLUMNS,
    TIME_SERIES_FUNCTIONS,
)
from core.time_series.write_time_series_csv import WriteTimeSeriesCsv
from ui.base.view_model import ViewModel
from ui.time_series.state.time_series_state import (
    TimeSeriesExported,
    TimeSeriesSourceState,
    TimeSeriesState,
    to_time_series_options,
    to_time_series_state,
)

COMPUTE_KEY = "compute_time_series"


class TimeSeriesViewModel(ViewModel):
    """The data of one time-series pane: where it comes from, and the audio a
    phonlab function is run on. Until a source is chosen, the pane is empty."""

    def __init__(
        self,
        compute_time_series: ComputeTimeSeries,
        write_time_series_csv: WriteTimeSeriesCsv,
    ):
        super().__init__()
        self.compute_time_series_use_case = compute_time_series
        self.write_time_series_csv_use_case = write_time_series_csv
        self.state = TimeSeriesState()
        self.series = TimeSeries()
        self.shown: list[str] = []
        self.x: np.ndarray | None = None
        self.fs = 0
        # The recording's sound file, and the folder each kind of data was last
        # exported to
        self.audio_path: str | None = None
        self.export_folders: dict[str, str] = {}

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

    def set_recording(self, audio_path: str | None, export_folders: dict[str, str]):
        self.audio_path = audio_path
        self.export_folders = export_folders

    def default_export_path(self) -> str:
        """The recording's name with `.csv`, in the folder this kind of data was last
        exported to, else in the recording's own folder"""
        audio = Path(self.audio_path or "data")
        source = self.state.source
        kind = "" if source is None else source.name
        folder = self.export_folders.get(kind) or str(audio.parent)
        return str(Path(folder, audio.stem + ".csv"))

    def export_csv(self, path: str):
        """Write every column of the data to `path`"""
        source = self.state.source
        if source is None:
            return
        self.write_time_series_csv_use_case(self.series, path)
        folder = str(Path(path).parent)
        if self.export_folders.get(source.name) != folder:
            self.state_changed.emit(TimeSeriesExported(source.name, folder))

    def status_text(self, t: float) -> str:
        """The value of each column shown at time `t`, for the status bar"""
        if self.state.is_loading:
            return ""
        values = self.series.values_at(t)
        if values is None:
            return ""
        return ", ".join(f"{name}: {values[name]:.4g}" for name in self.shown)

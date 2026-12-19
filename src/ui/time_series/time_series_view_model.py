from collections.abc import Generator
from dataclasses import replace
from pathlib import Path

import numpy as np

from core.time_series.entity.time_series import TimeSeries
from core.time_series.entity.time_series_file import TimeSeriesFile
from core.time_series.function_measure import FunctionMeasure
from core.time_series.list_time_series_files import ListTimeSeriesFiles
from core.time_series.mask_voiceless_frames import MaskVoicelessFrames
from core.time_series.read_time_series_file import ReadTimeSeriesFile
from core.time_series.time_series_functions import TIME_SERIES_FUNCTIONS
from core.time_series.track_time_series import TrackTimeSeries
from core.time_series.write_time_series_csv import WriteTimeSeriesCsv
from ui.base.view_model import ViewModel
from ui.common.series_tracker import SeriesTracker
from ui.time_series.state.time_series_state import (
    SeriesSettingState,
    TimeSeriesExported,
    TimeSeriesFileState,
    TimeSeriesPlanEntry,
    TimeSeriesSourceChosen,
    TimeSeriesSourceState,
    TimeSeriesState,
    to_series_setting_state,
    to_time_series_options,
    to_time_series_state,
)

COMPUTE_KEY = "compute_time_series"


class TimeSeriesViewModel(ViewModel):
    """The data of one time-series pane: where it comes from (a phonlab function run
    on the audio, or a file), and the audio. Until a source is chosen, the pane is
    empty."""

    def __init__(
        self,
        track_time_series: TrackTimeSeries,
        write_time_series_csv: WriteTimeSeriesCsv,
        read_time_series_file: ReadTimeSeriesFile,
        mask_voiceless_frames: MaskVoicelessFrames,
        list_time_series_files: ListTimeSeriesFiles,
    ):
        super().__init__()
        self.track_time_series_use_case = track_time_series
        self.write_time_series_csv_use_case = write_time_series_csv
        self.read_time_series_file_use_case = read_time_series_file
        self.mask_voiceless_frames_use_case = mask_voiceless_frames
        self.list_time_series_files_use_case = list_time_series_files
        self.state = TimeSeriesState()
        self.series = TimeSeries()
        # Data measured in the background, a chunk at a time
        self.tracker = SeriesTracker(self, COMPUTE_KEY)
        # Where the window starts (s): the data there is measured first
        self.window_start = 0.0
        self.shown: list[str] = []
        self.x: np.ndarray | None = None
        self.fs = 0
        # The recording's sound file, and the folder each kind of data was last
        # exported to
        self.audio_path: str | None = None
        self.export_folders: dict[str, str] = {}
        # The project and the recording's name in it, if it is in a project
        self.project_dir: str | None = None
        self.file_stem: str | None = None
        # The recording's files of time-series data, by path
        self.files: dict[str, TimeSeriesFile] | None = None
        # The columns to show once a source given by a plan entry has its data
        self.wanted_columns: tuple[str, ...] | None = None
        # Whether the source getting its data is the user's choice, which is told
        # once its columns are known
        self.user_chose = False

    @staticmethod
    def function_names() -> list[str]:
        return list(TIME_SERIES_FUNCTIONS)

    @staticmethod
    def function_settings(name: str) -> tuple[SeriesSettingState, ...]:
        """What phonlab function `name` can be asked, for its settings dialog"""
        return tuple(
            to_series_setting_state(setting)
            for setting in TIME_SERIES_FUNCTIONS[name].settings
        )

    def _emit(self, state: TimeSeriesState):
        self.state = state
        self.state_changed.emit(state)

    def set_audio(self, x: np.ndarray, fs: int):
        """The audio phonlab functions run on. The source is measured again when
        the audio changes (an edit makes a new array)."""
        if x is self.x and fs == self.fs:
            return
        self.x, self.fs = x, fs
        source = self.state.source
        # A file's data needs the audio only to find its voiceless frames
        if source is not None and (not source.is_file or source.voiced_only):
            self._compute(source)

    def choose_source(self, source: TimeSeriesSourceState):
        """The user gives the pane a source"""
        self.wanted_columns = None
        self.user_chose = True
        self._compute(source)

    def plan_entry(self) -> TimeSeriesPlanEntry | None:
        """The kind of source the pane has, for the same pane of another recording;
        None if it has none, or a file another recording has none like"""
        source = self.state.source
        if source is None or (source.is_file and not source.name):
            return None
        return TimeSeriesPlanEntry(
            replace(source, path=""), source.is_file, tuple(self.shown)
        )

    def apply_plan_entry(self, entry: TimeSeriesPlanEntry):
        """Give the pane the kind of source another recording's pane had: the same
        function and settings, or this recording's file of the same kind, if it
        has one"""
        source = entry.source
        if entry.from_file:
            path = next(
                (f.path for f in self.data_files() if f.kind == source.name), None
            )
            if path is None:
                return
            source = replace(source, path=path)
        self.wanted_columns = entry.columns or None
        self.user_chose = False
        self._compute(source)

    def data_files(self) -> list[TimeSeriesFileState]:
        """The recording's files of time-series data, as the project knows them"""
        if self.files is None:
            files = (
                self.list_time_series_files_use_case(self.project_dir, self.file_stem)
                if self.project_dir is not None and self.file_stem is not None
                else []
            )
            self.files = {file.path: file for file in files}
        return [TimeSeriesFileState(f.kind, f.path) for f in self.files.values()]

    def _compute(self, source: TimeSeriesSourceState):
        if not source.is_file:
            function = TIME_SERIES_FUNCTIONS.get(source.name)
            if function is None:
                message = self.tr("No such phonlab function: {}").format(source.name)
                self._emit(TimeSeriesState(source=source, error=message))
                return
            # every setting, in order and within its limits
            source = replace(source, settings=function.complete(source.settings))
        self.tracker.stop()  # data measured for the source before is no use
        self._emit(TimeSeriesState(source=source, is_loading=True))
        if source.is_file:
            self._read(source)
            return
        if self.x is None:
            return  # measured once the audio comes (set_audio)
        measure = FunctionMeasure(source.name, to_time_series_options(source))
        task = self.track_time_series_use_case(
            self.x, self.fs, measure, self.window_start
        )
        self._track(source, task)

    def _read(self, source: TimeSeriesSourceState):
        """Read a file's data, as the project reads its kind of file, and find its
        voiceless frames if asked"""
        file = (self.files or {}).get(source.path)
        duration = len(self.x) / self.fs if self.x is not None and self.fs else None
        try:
            series = self.read_time_series_file_use_case(
                source.path, file.series_format if file else None, duration
            )
        except (ValueError, OSError) as err:
            self._emit(TimeSeriesState(source=source, error=str(err)))
            return
        if not source.voiced_only:
            self._set_series(source, series)
        elif self.x is not None:
            task = self.mask_voiceless_frames_use_case(
                series, self.x, self.fs, to_time_series_options(source)
            )
            self._track(source, task)
        # else masked once the audio comes (set_audio)

    def _track(
        self, source: TimeSeriesSourceState, task: Generator[TimeSeries, None, None]
    ):
        """Get the source's data in the background, showing each chunk as it
        comes"""

        def on_chunk(chunk: TimeSeries, is_first: bool):
            self._set_series(source, self.tracker.series, is_loading=True)

        def on_finished():
            if source == self.state.source and self.state.is_loading:
                self._emit(replace(self.state, is_loading=False))

        def on_error(error: Exception):
            self._emit(TimeSeriesState(source=source, error=str(error)))

        self.tracker.start(task, on_chunk, on_finished, on_error)

    def _set_series(
        self,
        source: TimeSeriesSourceState,
        series: TimeSeries,
        is_loading: bool = False,
    ):
        if source != self.state.source:
            return  # another source was chosen meanwhile
        self.series = series
        if self.wanted_columns is not None:
            self.shown = [name for name in series.names if name in self.wanted_columns]
            self.wanted_columns = None
        elif not (self.shown and set(self.shown) <= set(series.names)):
            # A new kind of data: show its default columns. The same kind measured
            # again (new settings or audio) keeps the columns chosen.
            function = TIME_SERIES_FUNCTIONS.get(source.name)
            defaults = (
                function.default_columns
                if function and function.default_columns
                else series.names[:1]
            )
            self.shown = [name for name in defaults if name in series.columns]
        state = to_time_series_state(source, series, self.shown)
        self._emit(replace(state, is_loading=is_loading))
        if self.user_chose:
            self.user_chose = False
            self.state_changed.emit(TimeSeriesSourceChosen())

    def set_voiced_only(self, voiced_only: bool):
        """Blank the frames phon.VAD() finds voiceless, or stop blanking them, by
        measuring again"""
        source = self.state.source
        if source is None or source.voiced_only == voiced_only:
            return
        self.user_chose = True
        self._compute(replace(source, voiced_only=voiced_only))

    def set_columns(self, names: list[str]):
        """Show the columns `names`, in the source's order"""
        source = self.state.source
        if source is None or not self.state.available:
            return
        self.shown = [name for name in self.series.names if name in names]
        state = to_time_series_state(source, self.series, self.shown)
        self._emit(replace(state, is_loading=self.state.is_loading))
        self.state_changed.emit(TimeSeriesSourceChosen())

    def set_recording(
        self,
        audio_path: str | None,
        export_folders: dict[str, str],
        project_dir: str | None = None,
        file_stem: str | None = None,
    ):
        self.audio_path = audio_path
        self.export_folders = export_folders
        if (project_dir, file_stem) != (self.project_dir, self.file_stem):
            self.project_dir, self.file_stem = project_dir, file_stem
            self.files = None  # listed again when asked

    def default_export_path(self) -> str:
        """The recording's name with `.csv`, in the folder this kind of data was last
        exported to, else in the recording's own folder"""
        audio = Path(self.audio_path or "data")
        source = self.state.source
        kind = "" if source is None else source.name
        folder = self.export_folders.get(kind) or str(audio.parent)
        return str(Path(folder, audio.stem + ".csv"))

    def set_window_start(self, sec: float):
        """The window now starts at `sec`: data measured from now on starts there"""
        self.window_start = sec

    def export_csv(self, path: str):
        """Write every column of the data to `path`, once it is all measured"""
        source = self.state.source
        if source is None or self.state.is_loading:
            return
        self.write_time_series_csv_use_case(self.series, path)
        folder = str(Path(path).parent)
        if self.export_folders.get(source.name) != folder:
            self.state_changed.emit(TimeSeriesExported(source.name, folder))

    def set_columns(self, names: list[str]):
        """Show the columns `names`, in the source's order"""
        source = self.state.source
        if source is None or self.state.is_loading:
            return
        self.shown = [name for name in self.series.names if name in names]
        self._emit(to_time_series_state(source, self.series, self.shown))

    def status_text(self, t: float) -> str:
        """The value of each column shown at time `t`, for the status bar"""
        values = self.series.values_at(t)
        if values is None:
            return ""
        return ", ".join(f"{name}: {values[name]:.4g}" for name in self.shown)

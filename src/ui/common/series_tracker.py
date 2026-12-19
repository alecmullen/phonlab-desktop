from collections.abc import Callable, Generator

from PyQt6.QtCore import pyqtSlot

from core.time_series.entity.time_series import TimeSeries
from ui.base.view_model import ViewModel


class SeriesTracker:
    """Measures a time series in the background for `view_model`, a chunk at a
    time (see TrackTimeSeries), and keeps the chunks merged in `series`. Starting
    again, or stopping, drops what an earlier start has still to give."""

    def __init__(self, view_model: ViewModel, key: str):
        self.view_model = view_model
        self.key = key
        self.series = TimeSeries()
        self._generation = 0

    @property
    def is_running(self) -> bool:
        return self.key in self.view_model.job_managers

    def start(
        self,
        task: Generator[TimeSeries, None, None],
        on_chunk: Callable[[TimeSeries, bool], None],
        on_finished: Callable[[], None],
        on_error: Callable[[Exception], None],
    ):
        """Run `task`, calling `on_chunk(chunk, is_first)` as each chunk is merged
        into `series`, `on_error` if it fails, and `on_finished` when it ends,
        failed or not"""
        self.stop()
        generation = self._generation
        is_first = True

        def is_current() -> bool:
            return generation == self._generation

        @pyqtSlot(object)
        def chunk_done(chunk: TimeSeries):
            nonlocal is_first
            if not is_current():
                return
            self.series = self.series.merged_with(chunk)
            first, is_first = is_first, False
            on_chunk(chunk, first)

        @pyqtSlot(object)
        def failed(error: Exception):
            if is_current():
                on_error(error)

        @pyqtSlot()
        def finished():
            if is_current():
                on_finished()

        self.view_model.launch_task(
            self.key, task, chunk_done, failed, on_finished=finished
        )

    def stop(self):
        """Stop measuring and forget the series"""
        self._generation += 1
        self.view_model.close_thread(self.key)
        self.series = TimeSeries()

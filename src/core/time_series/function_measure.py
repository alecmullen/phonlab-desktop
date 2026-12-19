from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from core.time_series.entity.time_series_options import TimeSeriesOptions
from core.time_series.series_measure import SeriesMeasure
from core.time_series.time_series_functions import TIME_SERIES_FUNCTIONS
from core.voicing.voiceless_frames import without_voiceless_frames


@dataclass(frozen=True)
class FunctionMeasure(SeriesMeasure):
    """A phonlab function (a key of TIME_SERIES_FUNCTIONS) run with `options`, for
    TrackTimeSeries. With `options.voiced_only`, VAD looks for voicing in the same
    pitch range as the function. Level columns are made relative to the loudest
    sample of the whole recording, as if it had been measured all at once."""

    function: str
    options: TimeSeriesOptions = field(default_factory=TimeSeriesOptions)
    # The loudest sample of the recording (prepare)
    peak: float = 0.0

    @property
    def _settings(self) -> dict[str, float]:
        return TIME_SERIES_FUNCTIONS[self.function].complete(self.options.settings)

    @property
    def step_sec(self) -> float:
        return TIME_SERIES_FUNCTIONS[self.function].frame_step(self._settings)

    @property
    def margin_sec(self) -> float:
        return TIME_SERIES_FUNCTIONS[self.function].margin(self._settings)

    def prepare(self, x: np.ndarray, fs: int, first: np.ndarray) -> "FunctionMeasure":
        return replace(self, peak=float(np.max(np.abs(x))) if len(x) else 0.0)

    def measure(self, x: np.ndarray, fs: int) -> pd.DataFrame:
        series_function = TIME_SERIES_FUNCTIONS[self.function]
        df = series_function.run(x, fs, self._settings)
        df = df[[c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]]
        # The function scaled `x` to its own loudest sample
        here = float(np.max(np.abs(x))) if len(x) else 0.0
        if self.peak > 0 and here > 0:
            shift = 20 * np.log10(here / self.peak)
            for column in series_function.level_columns:
                if column in df.columns:
                    df = df.assign(**{column: df[column] + shift})
        if self.options.voiced_only:
            columns = [str(c) for c in df.columns if c != "sec"]
            df = without_voiceless_frames(
                df,
                x,
                fs,
                self.options.voicing_threshold,
                columns,
                self.options.f0_range,
            )
        return df

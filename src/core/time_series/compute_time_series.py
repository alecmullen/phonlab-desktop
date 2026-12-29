from collections.abc import Generator

import numpy as np

from core.base.use_case import UseCase
from core.time_series.entity.time_series import TimeSeries
from core.time_series.entity.time_series_options import TimeSeriesOptions
from core.time_series.frame_to_time_series import frame_to_time_series
from core.time_series.time_series_functions import TIME_SERIES_FUNCTIONS
from core.voicing.voiceless_frames import without_voiceless_frames


class ComputeTimeSeries(UseCase[TimeSeries]):
    """Run the phonlab function named `function` (a key of TIME_SERIES_FUNCTIONS) on
    audio samples `x` at rate `fs`. With `options.voiced_only`, VAD looks for voicing
    in the same pitch range as the function."""

    def __call__(
        self,
        function: str,
        x: np.ndarray,
        fs: int,
        options: TimeSeriesOptions | None = None,
    ) -> Generator[TimeSeries, None, None]:
        options = options or TimeSeriesOptions()
        series_function = TIME_SERIES_FUNCTIONS[function]
        df = series_function.run(x, fs, series_function.complete(options.settings))
        if options.voiced_only:
            columns = [str(c) for c in df.columns if c != "sec"]
            df = without_voiceless_frames(
                df,
                x,
                fs,
                options.voicing_threshold,
                columns,
                options.f0_range,
            )
        yield frame_to_time_series(df)

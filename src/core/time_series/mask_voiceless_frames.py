from collections.abc import Generator
from dataclasses import replace

import numpy as np
import pandas as pd

from core.base.use_case import UseCase
from core.time_series.entity.time_series import TimeSeries
from core.time_series.entity.time_series_options import TimeSeriesOptions
from core.voicing.voiceless_frames import without_voiceless_frames


class MaskVoicelessFrames(UseCase[TimeSeries]):
    """`series` with every column NaN in the frames that phon.VAD() does not find
    voiced in audio samples `x` at rate `fs`, as with the voiced frames only of
    ComputeTimeSeries, for data read from a file"""

    def __call__(
        self,
        series: TimeSeries,
        x: np.ndarray,
        fs: int,
        options: TimeSeriesOptions,
    ) -> Generator[TimeSeries, None, None]:
        df = pd.DataFrame({"sec": series.sec} | series.columns)
        masked = without_voiceless_frames(
            df,
            x,
            fs,
            options.voicing_threshold,
            series.names,
            (options.f0_min, options.f0_max),
        )
        yield replace(
            series,
            columns={name: masked[name].to_numpy(dtype=float) for name in series.names},
        )

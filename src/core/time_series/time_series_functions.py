from collections.abc import Callable

import numpy as np
import pandas as pd
import phonlab as phon

from core.time_series.entity.time_series_options import TimeSeriesOptions

# Phonlab functions that measure audio over time. Each takes (samples, fs,
# options) and returns a DataFrame with a `sec` column and a column per measurement.
TIME_SERIES_FUNCTIONS: dict[
    str, Callable[[np.ndarray, int, TimeSeriesOptions], pd.DataFrame]
] = {
    "get_f0": lambda x, fs, o: phon.get_f0(
        x, fs, f0_range=[o.f0_min, o.f0_max], step=o.step
    ),
}

# The columns shown first from each function's results
DEFAULT_COLUMNS: dict[str, list[str]] = {
    "get_f0": ["f0"],
}

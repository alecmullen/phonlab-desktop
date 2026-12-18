import pandas as pd

from core.time_series.entity.time_series import TimeSeries


def frame_to_time_series(df: pd.DataFrame, time_column: str = "sec") -> TimeSeries:
    """The numeric columns of `df` as a time series, in order of `time_column`"""
    df = df.sort_values(time_column)
    columns = {
        str(name): df[name].to_numpy(dtype=float)
        for name in df.columns
        if name != time_column and pd.api.types.is_numeric_dtype(df[name])
    }
    return TimeSeries(df[time_column].to_numpy(dtype=float), columns)

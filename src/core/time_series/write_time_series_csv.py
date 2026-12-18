import pandas as pd

from core.base.use_case_sync import UseCaseSync
from core.time_series.entity.time_series import TimeSeries


class WriteTimeSeriesCsv(UseCaseSync[None]):
    """Write a time series to a CSV file: a line of column names, then a line per
    frame with its time (`sec`) and the value of every column"""

    def __call__(self, series: TimeSeries, path: str) -> None:
        pd.DataFrame({"sec": series.sec} | series.columns).to_csv(path, index=False)

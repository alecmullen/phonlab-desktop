import numpy as np

from core.time_series.entity.time_series import TimeSeries


def make_series() -> TimeSeries:
    sec = np.arange(0, 1, 0.01)
    return TimeSeries(sec, {"f0": 100 + sec * 10, "rms": sec * 2})


def test_names_are_the_columns_in_order():
    assert make_series().names == ["f0", "rms"]


def test_values_at_takes_the_nearest_frame():
    values = make_series().values_at(0.104)

    assert values is not None
    assert np.isclose(values["f0"], 101.0)
    assert np.isclose(values["rms"], 0.2)


def test_values_at_is_none_away_from_the_frames():
    assert make_series().values_at(5.0) is None
    assert make_series().values_at(-0.5) is None
    assert TimeSeries().values_at(0.0) is None

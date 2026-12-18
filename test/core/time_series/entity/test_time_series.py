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


def make_piece(*secs: float) -> TimeSeries:
    """Frames at `secs`, each value 1000 times its time"""
    sec = np.array(secs)
    return TimeSeries(sec, {"F1": sec * 1000, "F2": sec * 2000})


def test_an_empty_series_has_no_frames_and_no_columns():
    series = TimeSeries()

    assert len(series.sec) == 0 and series.names == [] and series.attrs == {}


def test_merged_with_interleaves_frames_in_time_order():
    merged = make_piece(0.03, 0.04).merged_with(make_piece(0.01, 0.02))

    np.testing.assert_array_equal(merged.sec, [0.01, 0.02, 0.03, 0.04])
    np.testing.assert_array_equal(merged.columns["F1"], [10, 20, 30, 40])
    assert merged.names == ["F1", "F2"]


def test_merged_with_an_empty_series_takes_the_others_columns_and_attrs():
    piece = TimeSeries(np.array([0.01]), {"F1": np.array([500.0])}, {"order": 12})

    merged = TimeSeries().merged_with(piece)

    assert merged.names == ["F1"] and merged.attrs == {"order": 12}


def test_a_column_only_one_series_has_is_blank_in_the_others_frames():
    other = TimeSeries(np.array([0.05]), {"f0": np.array([100.0])})

    merged = make_piece(0.01).merged_with(other)

    assert merged.names == ["F1", "F2", "f0"]
    np.testing.assert_array_equal(merged.columns["F1"], [10, np.nan])
    np.testing.assert_array_equal(merged.columns["f0"], [np.nan, 100])


def test_between_includes_both_ends():
    window = make_piece(0.01, 0.02, 0.03, 0.04, 0.05).between(0.02, 0.04)

    np.testing.assert_array_equal(window.sec, [0.02, 0.03, 0.04])
    np.testing.assert_array_equal(window.columns["F1"], [20, 30, 40])


def test_between_outside_the_series_is_empty_with_its_columns():
    window = make_piece(0.01, 0.02).between(5.0, 6.0)

    assert len(window.sec) == 0 and window.names == ["F1", "F2"]

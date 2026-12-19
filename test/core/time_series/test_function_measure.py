import numpy as np
import pandas as pd
import pytest

import core.time_series.function_measure as function_measure_module
import core.time_series.track_time_series as track_time_series_module
from core.time_series.entity.time_series import TimeSeries
from core.time_series.entity.time_series_options import TimeSeriesOptions
from core.time_series.frame_to_time_series import frame_to_time_series
from core.time_series.function_measure import FunctionMeasure
from core.time_series.track_time_series import TrackTimeSeries

FS = 16000


def tone(seconds: float = 1.0) -> np.ndarray:
    t = np.arange(int(seconds * FS)) / FS
    return np.sin(2 * np.pi * 150 * t) * np.hanning(len(t))


def track(x: np.ndarray, measure: FunctionMeasure) -> TimeSeries:
    merged = TimeSeries()
    for chunk in TrackTimeSeries()(x, FS, measure):
        merged = merged.merged_with(chunk)
    return merged


def test_get_f0_finds_the_pitch_of_a_tone():
    series = track(tone(), FunctionMeasure("get_f0"))

    assert series.names == ["f0", "rms", "c", "HNR"]
    middle = series.values_at(0.5)
    assert middle is not None
    assert abs(middle["f0"] - 150) < 5


def test_get_f0_uses_the_step_given():
    measure = FunctionMeasure("get_f0", TimeSeriesOptions({"step": 0.01}))

    series = track(tone(), measure)

    assert measure.step_sec == 0.01
    assert np.median(np.diff(series.sec)) == pytest.approx(0.01)


def test_get_f0_needs_two_periods_of_its_lowest_f0_each_side():
    assert FunctionMeasure(
        "get_f0", TimeSeriesOptions({"f0_min": 50})
    ).margin_sec == pytest.approx(0.04)


def test_chunks_measure_as_the_whole_recording_would(
    monkeypatch: pytest.MonkeyPatch,
):
    # loud then quiet, in 1 s chunks: rms stays relative to the loudest sample
    x = np.concatenate([tone(), tone() * 0.1, tone()])
    whole = track(x, FunctionMeasure("get_f0"))

    monkeypatch.setattr(track_time_series_module, "TIME_SERIES_CHUNK_SEC", 1)
    chunked = track(x, FunctionMeasure("get_f0"))

    np.testing.assert_allclose(chunked.sec, whole.sec, atol=2e-6)
    np.testing.assert_allclose(chunked.columns["f0"], whole.columns["f0"], atol=1e-6)
    np.testing.assert_allclose(chunked.columns["rms"], whole.columns["rms"], atol=0.01)


def test_voiced_only_masks_with_the_same_pitch_range(
    monkeypatch: pytest.MonkeyPatch,
):
    calls = []

    def fake_mask(df, x, fs, threshold, columns, f0_range):  # noqa: ANN001, ANN202
        calls.append((threshold, columns, f0_range))
        return df

    monkeypatch.setattr(function_measure_module, "without_voiceless_frames", fake_mask)
    options = TimeSeriesOptions(
        {"f0_min": 75, "f0_max": 300}, voiced_only=True, voicing_threshold=0.7
    )

    track(tone(), FunctionMeasure("get_f0", options))

    assert calls == [(0.7, ["f0", "rms", "c", "HNR"], (75, 300))]


def test_frames_become_a_series_in_time_order_with_numeric_columns_only():
    df = pd.DataFrame({"sec": [0.2, 0.1], "f0": [120.0, 110.0], "note": ["b", "a"]})

    series = frame_to_time_series(df)

    assert series.sec.tolist() == [0.1, 0.2]
    assert series.names == ["f0"]
    assert series.columns["f0"].tolist() == [110.0, 120.0]

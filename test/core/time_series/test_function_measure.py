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


def voice(seconds: float = 1.0) -> np.ndarray:
    """A 150 Hz tone with harmonics and a little noise, fading in and out"""
    t = np.arange(int(seconds * FS)) / FS
    x = sum(np.sin(2 * np.pi * 150 * k * t) / k for k in range(1, 20))
    noise = np.random.default_rng(1).normal(0, 0.01, len(t))
    return (x + noise) * (0.1 + np.hanning(len(t)))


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


@pytest.mark.parametrize("function, level", [("get_f0", "rms"), ("CPP", "cpp")])
def test_chunks_measure_as_the_whole_recording_would(
    monkeypatch: pytest.MonkeyPatch, function: str, level: str
):
    # loud then quiet, in 1 s chunks: levels stay relative to the recording's peak
    x = np.concatenate([voice(), voice() * 0.1, voice()])
    whole = track(x, FunctionMeasure(function))

    monkeypatch.setattr(track_time_series_module, "TIME_SERIES_CHUNK_SEC", 1)
    chunked = track(x, FunctionMeasure(function))

    np.testing.assert_allclose(chunked.sec, whole.sec, atol=2e-6)
    np.testing.assert_allclose(chunked.columns["f0"], whole.columns["f0"], atol=1e-6)
    np.testing.assert_allclose(chunked.columns[level], whole.columns[level], atol=0.01)


def test_voiced_only_masks_with_the_same_pitch_range(
    monkeypatch: pytest.MonkeyPatch,
):
    calls = []

    def fake_mask(df, x, fs, threshold, columns, f0_range, scale):  # noqa: ANN001, ANN202
        calls.append((threshold, columns, f0_range, scale))
        return df

    monkeypatch.setattr(function_measure_module, "without_voiceless_frames", fake_mask)
    options = TimeSeriesOptions(
        {"f0_min": 75, "f0_max": 300}, voiced_only=True, voicing_threshold=0.7
    )

    track(tone(), FunctionMeasure("get_f0", options))

    assert calls == [(0.7, ["f0", "rms", "c", "HNR"], (75, 300), None)]


def test_frames_become_a_series_in_time_order_with_numeric_columns_only():
    df = pd.DataFrame({"sec": [0.2, 0.1], "f0": [120.0, 110.0], "note": ["b", "a"]})

    series = frame_to_time_series(df)

    assert series.sec.tolist() == [0.1, 0.2]
    assert series.names == ["f0"]
    assert series.columns["f0"].tolist() == [110.0, 120.0]


def pulses(f0: float = 150.0) -> np.ndarray:
    """A second of a pulse train: a voice-like source with harmonics, which a
    cepstrum needs to find a period"""
    x = np.zeros(FS)
    x[:: round(FS / f0)] = 1.0
    return x


def test_cpp_measures_a_pulse_trains_pitch():
    series = track(pulses(), FunctionMeasure("CPP"))

    assert series.names == ["f0", "cpp"]
    middle = series.values_at(0.5)
    assert middle is not None
    assert abs(middle["f0"] - 150) < 5
    assert np.median(np.diff(series.sec)) == pytest.approx(0.002)

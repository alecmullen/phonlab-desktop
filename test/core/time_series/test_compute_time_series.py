import numpy as np
import pandas as pd
import pytest

import core.time_series.compute_time_series as compute_module
from core.time_series.compute_time_series import ComputeTimeSeries
from core.time_series.entity.time_series_options import TimeSeriesOptions
from core.time_series.frame_to_time_series import frame_to_time_series

FS = 16000


def tone() -> np.ndarray:
    t = np.arange(FS) / FS
    return np.sin(2 * np.pi * 150 * t) * np.hanning(FS)


def test_get_f0_finds_the_pitch_of_a_tone():
    series = ComputeTimeSeries().run_sync("get_f0", tone(), FS)

    assert series.names == ["f0", "rms", "c", "HNR"]
    middle = series.values_at(0.5)
    assert middle is not None
    assert abs(middle["f0"] - 150) < 5


def test_get_f0_uses_the_step_given():
    options = TimeSeriesOptions({"step": 0.01})

    series = ComputeTimeSeries().run_sync("get_f0", tone(), FS, options)

    assert np.median(np.diff(series.sec)) == pytest.approx(0.01)


def test_voiced_only_masks_with_the_same_pitch_range(
    monkeypatch: pytest.MonkeyPatch,
):
    calls = []

    def fake_mask(df, x, fs, threshold, columns, f0_range):  # noqa: ANN001, ANN202
        calls.append((threshold, columns, f0_range))
        return df

    monkeypatch.setattr(compute_module, "without_voiceless_frames", fake_mask)
    options = TimeSeriesOptions(
        {"f0_min": 75, "f0_max": 300}, voiced_only=True, voicing_threshold=0.7
    )

    ComputeTimeSeries().run_sync("get_f0", tone(), FS, options)

    assert calls == [(0.7, ["f0", "rms", "c", "HNR"], (75, 300))]


def test_frames_become_a_series_in_time_order_with_numeric_columns_only():
    df = pd.DataFrame({"sec": [0.2, 0.1], "f0": [120.0, 110.0], "note": ["b", "a"]})

    series = frame_to_time_series(df)

    assert series.sec.tolist() == [0.1, 0.2]
    assert series.names == ["f0"]
    assert series.columns["f0"].tolist() == [110.0, 120.0]

import numpy as np
import pandas as pd
import pytest

import core.voicing.voiceless_frames as voiceless_frames_module
from core.time_series.entity.time_series import TimeSeries
from core.time_series.entity.time_series_options import TimeSeriesOptions
from core.time_series.mask_voiceless_frames import MaskVoicelessFrames


def test_every_column_of_a_voiceless_frame_is_blank(monkeypatch: pytest.MonkeyPatch):
    calls = []

    def fake_vad(x: np.ndarray, fs: int, **kwargs: object) -> pd.DataFrame:
        calls.append(kwargs)
        return pd.DataFrame({"sec": [0.0, 0.1], "voiced": [True, False]})

    monkeypatch.setattr(voiceless_frames_module.phon, "VAD", fake_vad)
    series = TimeSeries(
        np.array([0.0, 0.1]),
        {"f0": np.array([100.0, 110]), "F1": np.array([500.0, 600])},
    )
    options = TimeSeriesOptions({"f0_min": 75, "f0_max": 300}, voicing_threshold=0.6)

    masked = MaskVoicelessFrames().run_sync(series, np.zeros(100), 100, options)

    assert masked.sec.tolist() == [0.0, 0.1]
    assert masked.columns["f0"][0] == 100.0 and np.isnan(masked.columns["f0"][1])
    assert np.isnan(masked.columns["F1"][1])
    assert calls == [{"f0_range": [75, 300], "threshold": 0.6, "scale": True}]

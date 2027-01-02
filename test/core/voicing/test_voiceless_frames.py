import numpy as np
import pandas as pd
import pytest

import core.voicing.voiceless_frames as voiceless_frames_module
from core.voicing.voiceless_frames import without_voiceless_frames

X = np.zeros(100)
FS = 100


@pytest.fixture
def vad_calls(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    """phon.VAD finds the first of three frames voiceless; its calls are kept"""
    calls: list[dict] = []

    def fake_vad(x: np.ndarray, fs: int, **kwargs: object) -> pd.DataFrame:
        calls.append(kwargs)
        return pd.DataFrame({"sec": [0.0, 0.1, 0.2], "voiced": [False, True, True]})

    monkeypatch.setattr(voiceless_frames_module.phon, "VAD", fake_vad)
    return calls


def frames() -> pd.DataFrame:
    return pd.DataFrame(
        {"sec": [0.0, 0.1, 0.2], "f0": [100.0, 110, 120], "rms": [1.0, 2, 3]}
    )


def test_the_columns_of_voiceless_frames_are_blanked(vad_calls: list[dict]):
    df = without_voiceless_frames(frames(), X, FS, 0.5, ["f0"])

    assert np.isnan(df["f0"].iloc[0])
    assert df["f0"].iloc[1:].tolist() == [110.0, 120.0]
    assert df["rms"].tolist() == [1.0, 2.0, 3.0]  # not one of the columns


def test_the_frames_given_are_not_changed(vad_calls: list[dict]):
    df = frames()

    without_voiceless_frames(df, X, FS, 0.5, ["f0", "rms"])

    assert df.equals(frames())


def test_vad_gets_the_threshold_and_its_own_pitch_range(vad_calls: list[dict]):
    without_voiceless_frames(frames(), X, FS, 0.6, ["f0"])

    assert vad_calls == [{"threshold": 0.6, "scale": True}]


def test_vad_looks_for_voicing_in_the_pitch_range_given(vad_calls: list[dict]):
    without_voiceless_frames(frames(), X, FS, 0.6, ["f0"], f0_range=(75, 300))

    assert vad_calls == [{"f0_range": [75, 300], "threshold": 0.6, "scale": True}]

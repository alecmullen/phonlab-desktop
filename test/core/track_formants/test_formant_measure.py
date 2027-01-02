import numpy as np
import pandas as pd
import pytest

import core.time_series.track_time_series as track_time_series_module
import core.track_formants.measure_formants as measure_formants_module
from core.time_series.entity.time_series import TimeSeries
from core.time_series.time_series_lock import TIME_SERIES_LOCK
from core.time_series.track_time_series import TrackTimeSeries
from core.track_formants.entity.formant_method import FormantMethod
from core.track_formants.entity.formant_options import (
    FormantOptions,
    FormantSpeakerType,
)
from core.track_formants.formant_measure import FormantMeasure

FS = 1000


@pytest.fixture
def short_chunks(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(track_time_series_module, "TIME_SERIES_CHUNK_SEC", 3)


@pytest.fixture(autouse=True)
def audio_as_it_is(monkeypatch: pytest.MonkeyPatch):
    """Keep the ramp's samples, which say where in the file a segment starts"""
    monkeypatch.setattr(
        measure_formants_module.phon, "prep_audio", lambda x, fs, **kwargs: (x, fs)
    )


@pytest.fixture
def ifc_calls(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    """A fake IFC_formants that, like the real one, measures every 10 ms from
    0.01 s. Its audio is the ramp `np.arange(n) / FS`, so a segment's first
    sample says where in the file it starts, and each frame's F1 is set to its
    absolute time (x 1000) to show that frames are placed correctly."""
    calls = []

    def fake_ifc_formants(
        x: np.ndarray, fs: int, preemph: float, speaker: int
    ) -> pd.DataFrame:
        calls.append(
            {"start": x[0] if len(x) else None, "fs": fs, "preemph": preemph,
             "speaker": speaker, "locked": TIME_SERIES_LOCK.locked()}
        )  # fmt: skip
        sec = np.arange(0.01, len(x) / fs - 0.02, 0.01)
        start = x[0] if len(x) else 0.0
        f = (start + sec) * 1000
        return pd.DataFrame(
            {"sec": sec, "F1": f, "F2": f + 1, "F3": f + 2, "F4": f + 3}
        )

    monkeypatch.setattr(measure_formants_module.phon, "IFC_formants", fake_ifc_formants)
    return calls


def ramp(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * FS)) / FS


def track(
    seconds: float, options: FormantOptions | None = None, priority_sec: float = 0.0
) -> list[TimeSeries]:
    measure = FormantMeasure(options or FormantOptions())
    return list(TrackTimeSeries()(ramp(seconds), FS, measure, priority_sec))


def test_short_file_is_one_chunk_with_the_params(ifc_calls: list[dict]):
    chunks = track(2, FormantOptions(preemphasis=0.9, speaker=FormantSpeakerType.SHORT))

    assert len(chunks) == 1
    assert ifc_calls == [
        {"start": 0.0, "fs": FS, "preemph": 0.9, "speaker": 2, "locked": True}
    ]
    assert "order" not in chunks[0].attrs  # IFC has no LPC order
    np.testing.assert_allclose(chunks[0].sec[:3], [0.01, 0.02, 0.03])
    np.testing.assert_allclose(chunks[0].columns["F1"][:2], [10, 20])
    np.testing.assert_allclose(
        [chunks[0].columns[f"F{n}"][0] for n in range(1, 5)], [10, 11, 12, 13]
    )


def test_track_columns_are_f1_to_f4(ifc_calls: list[dict]):
    [chunk] = track(1)

    assert chunk.names == ["F1", "F2", "F3", "F4"]


@pytest.fixture
def lpc_calls(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    """A fake LPC_formants that, like the real one, puts frames half a frame
    (15 ms) after the 10 ms grid. F1 is each frame's absolute time (x 1000)."""
    calls = []

    def fake_lpc_formants(
        x: np.ndarray,
        fs: int,
        preemph: float,
        order: int,
        step: float,
        length: float,
        scale: None,
    ) -> pd.DataFrame:
        calls.append({"start": x[0], "order": order})
        sec = np.arange(0.015, len(x) / fs - 0.015, 0.01)
        f = (x[0] + sec) * 1000
        return pd.DataFrame({"sec": sec, "F1": f, "F2": f, "F3": f, "F4": f, "F5": f})

    monkeypatch.setattr(measure_formants_module.phon, "LPC_formants", fake_lpc_formants)
    return calls


def test_frames_offset_from_the_grid_are_each_kept_by_one_chunk(
    short_chunks: None, lpc_calls: list[dict]
):
    options = FormantOptions(FormantMethod.LPC, order=12)

    chunks = track(10, options)

    sec = np.concatenate([c.sec for c in chunks])
    assert len(np.unique(sec)) == len(sec)  # no frame twice
    np.testing.assert_allclose(np.diff(np.sort(sec)), 0.01, atol=1e-9)  # no gaps
    for chunk in chunks:
        np.testing.assert_allclose(chunk.columns["F1"], chunk.sec * 1000, atol=1e-6)
        assert chunk.names == ["F1", "F2", "F3", "F4"]  # F5 is dropped


def test_automatic_order_is_chosen_once_from_the_whole_recording(
    short_chunks: None,
    lpc_calls: list[dict],
    monkeypatch: pytest.MonkeyPatch,
):
    chosen_from = []

    def fake_choose_order(x: np.ndarray, fs: int, length: float) -> int:
        chosen_from.append((x[0], len(x) / fs))
        return 14

    monkeypatch.setattr(measure_formants_module.phon, "choose_order", fake_choose_order)

    track(10, FormantOptions(FormantMethod.LPC), 7.0)

    assert chosen_from == [(0.0, 10.0)]
    assert [call["order"] for call in lpc_calls] == [14, 14, 14, 14]


def test_chunks_carry_the_lpc_order_used(short_chunks: None, lpc_calls: list[dict]):
    chunks = track(7, FormantOptions(FormantMethod.LPC, order=12))

    assert [c.attrs["order"] for c in chunks] == [12, 12, 12]


def test_ifc_frames_are_on_a_10_ms_grid_whatever_the_step():
    measure = FormantMeasure(FormantOptions(step=0.005))

    assert measure.step_sec == 0.01
    assert (
        FormantMeasure(FormantOptions(FormantMethod.LPC, step=0.005)).step_sec == 0.005
    )

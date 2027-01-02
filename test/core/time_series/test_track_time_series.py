import threading
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import pytest

import core.time_series.track_time_series as track_time_series_module
from core.play_audio.playback_gate import PLAYBACK_GATE
from core.time_series.series_measure import SeriesMeasure
from core.time_series.track_time_series import TrackTimeSeries

FS = 1000


@pytest.fixture(autouse=True)
def short_chunks(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(track_time_series_module, "TIME_SERIES_CHUNK_SEC", 3)


@dataclass
class FakeMeasure(SeriesMeasure):
    """Measures every `step` s from one step in. Its audio is the ramp
    `np.arange(n) / FS`, so a segment's first sample says where in the recording it
    starts, and each frame's value is its time there (x 1000), to show that frames
    are placed correctly."""

    step: float = 0.01
    margin: float = 1.0
    starts: list[float] = field(default_factory=list)
    prepared_from: list[float] = field(default_factory=list)
    is_prepared: bool = False

    @property
    def step_sec(self) -> float:
        return self.step

    @property
    def margin_sec(self) -> float:
        return self.margin

    @property
    def attrs(self) -> dict[str, float]:
        return {"prepared": float(self.is_prepared)}

    def prep_audio(self, x: np.ndarray, fs: int) -> np.ndarray:
        return x  # keep the ramp as it is

    def prepare(self, x: np.ndarray, fs: int) -> "FakeMeasure":
        self.prepared_from.append(len(x) / fs)
        self.is_prepared = True
        return self

    def measure(self, x: np.ndarray, fs: int) -> pd.DataFrame:
        start = float(x[0]) if len(x) else 0.0
        self.starts.append(start)
        sec = np.arange(self.step, len(x) / fs - self.step / 2, self.step)
        return pd.DataFrame({"sec": sec, "value": (start + sec) * 1000})


def ramp(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * FS)) / FS


def track(seconds: float, measure: FakeMeasure, priority_sec: float = 0.0) -> list:
    return list(TrackTimeSeries()(ramp(seconds), FS, measure, priority_sec))


def test_a_short_recording_is_one_chunk():
    chunks = track(2, FakeMeasure())

    assert len(chunks) == 1
    np.testing.assert_allclose(chunks[0].sec[:3], [0.01, 0.02, 0.03])
    assert chunks[0].names == ["value"]


def test_chunks_cover_the_recording_exactly_once():
    chunks = track(10, FakeMeasure())

    assert len(chunks) == 4  # 3 s chunks: 0-3, 3-6, 6-9, 9-
    sec = np.concatenate([c.sec for c in chunks])
    assert len(np.unique(sec)) == len(sec)  # no frame twice
    np.testing.assert_allclose(np.diff(np.sort(sec)), 0.01, atol=1e-9)  # no gaps
    # frames sit at their true times, whichever chunk measured them
    for chunk in chunks:
        np.testing.assert_allclose(chunk.columns["value"], chunk.sec * 1000, atol=1e-6)


def test_each_chunk_is_analyzed_with_the_measures_margin_each_side():
    measure = FakeMeasure()

    track(10, measure)

    assert sorted(measure.starts) == [0.0, 2.0, 5.0, 8.0]  # 0, 3, 6, 9 less 1 s


def test_the_margin_is_whole_frame_steps():
    measure = FakeMeasure(step=0.004, margin=0.01)

    chunks = track(7, measure)

    # 0.01 s is 2.5 steps, so 3 steps: 0.012 s
    assert sorted(measure.starts) == pytest.approx([0.0, 2.988, 5.988])
    sec = np.concatenate([c.sec for c in chunks])
    np.testing.assert_allclose(np.diff(np.sort(sec)), 0.004, atol=1e-6)


def test_chunks_are_whole_frame_steps_long():
    measure = FakeMeasure(step=0.007, margin=0)

    track(7, measure)

    # 3 s is 428.6 steps, so chunks of 429 steps: 3.003 s
    assert sorted(measure.starts) == pytest.approx([0.0, 3.003, 6.006])


def test_chunks_are_yielded_outward_from_the_priority_time():
    chunks = track(12, FakeMeasure(), priority_sec=7.0)

    # chunk 2 (6-9 s) first, then its neighbors (later one first), then chunk 0
    assert [round(c.sec[0]) for c in chunks] == [6, 9, 3, 0]


def test_priority_past_the_end_starts_at_the_last_chunk():
    chunks = track(7, FakeMeasure(), priority_sec=500.0)

    assert round(chunks[0].sec[0]) == 6


def test_the_measure_is_prepared_once_from_the_whole_recording():
    measure = FakeMeasure()

    chunks = track(10, measure, priority_sec=7.0)

    assert measure.prepared_from == [10.0]  # all of it, once
    assert all(chunk.attrs == {"prepared": 1.0} for chunk in chunks)


def run_in_thread(
    target: Callable[[], object],
) -> tuple[threading.Thread, threading.Event]:
    done = threading.Event()

    def run():
        target()
        done.set()

    thread = threading.Thread(target=run)
    thread.start()
    return thread, done


def test_measuring_does_not_start_a_chunk_while_audio_plays():
    measure = FakeMeasure()
    chunks = TrackTimeSeries()(ramp(10), FS, measure)
    next(chunks)

    with PLAYBACK_GATE.playing():
        thread, done = run_in_thread(lambda: next(chunks))
        assert not done.wait(0.2)  # waiting for playback to end
        assert len(measure.starts) == 1

    assert done.wait(5)
    thread.join()
    assert len(measure.starts) == 2


def test_measuring_waits_before_the_first_chunk_too():
    measure = FakeMeasure()

    with PLAYBACK_GATE.playing():
        thread, done = run_in_thread(
            lambda: next(TrackTimeSeries()(ramp(10), FS, measure))
        )
        assert not done.wait(0.2)
        assert measure.starts == [] and measure.prepared_from == []

    assert done.wait(5)
    thread.join()
    assert len(measure.starts) == 1

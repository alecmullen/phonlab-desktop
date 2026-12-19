import math
from collections.abc import Generator
from dataclasses import dataclass

import numpy as np

from core.base.use_case import UseCase
from core.play_audio.playback_gate import PLAYBACK_GATE
from core.time_series.entity.time_series import TimeSeries
from core.time_series.series_measure import SeriesMeasure
from res.constants import TIME_SERIES_CHUNK_SEC


class TrackTimeSeries(UseCase[TimeSeries]):
    """Measure a whole recording over time, a chunk at a time. Each yielded
    TimeSeries holds the frames of one chunk, timed from the start of `x`, with the
    measure's attrs. Chunks are yielded outward from the one containing
    `priority_sec`, so the part of the recording being looked at is measured first.
    Measuring waits for audio playback to end before starting each chunk (a chunk
    already under way finishes), because some measures make playback glitchy."""

    def __call__(
        self,
        x: np.ndarray,
        fs: int,
        measure: SeriesMeasure,
        priority_sec: float = 0.0,
    ) -> Generator[TimeSeries, None, None]:
        # The chunk and the margin in whole frame steps, so every chunk's frames
        # fall on one grid
        step = measure.step_sec
        chunks = _Chunks(
            length=max(1, round(TIME_SERIES_CHUNK_SEC / step)) * step,
            margin=math.ceil(measure.margin_sec / step - 1e-9) * step,
        )
        n_chunks = max(1, math.ceil(len(x) / fs / chunks.length - 1e-9))
        first = min(int(priority_sec // chunks.length), n_chunks - 1)
        # nearest chunks first; the later chunk when two are equally near
        order = sorted(range(n_chunks), key=lambda k: (abs(k - first), k < first))

        PLAYBACK_GATE.wait_until_idle()
        first_segment, _ = chunks.segment(x, fs, order[0])
        measure = measure.prepare(x, fs, first_segment)

        for k in order:
            PLAYBACK_GATE.wait_until_idle()
            yield _measure_chunk(x, fs, measure, chunks, k, k == n_chunks - 1)


@dataclass(frozen=True)
class _Chunks:
    """How a recording is cut: chunks of `length` seconds, each analyzed with
    `margin` seconds of audio each side"""

    length: float
    margin: float

    def segment(self, x: np.ndarray, fs: int, k: int) -> tuple[np.ndarray, float]:
        """The audio to analyze for chunk `k`, and where it starts in seconds"""
        start = max(0.0, k * self.length - self.margin)
        end = (k + 1) * self.length + self.margin
        return x[round(start * fs) : round(end * fs)], start


def _measure_chunk(
    x: np.ndarray,
    fs: int,
    measure: SeriesMeasure,
    chunks: _Chunks,
    k: int,
    is_last: bool,
) -> TimeSeries:
    chunk_start = round(k * chunks.length, 6)
    chunk_end = round((k + 1) * chunks.length, 6)
    segment, analysis_start = chunks.segment(x, fs, k)

    df = measure.measure(segment, fs)

    # Rounded, so a frame is in or out of a chunk however its time is computed
    sec = np.round(df["sec"].to_numpy(dtype=float) + analysis_start, 6)
    # the last chunk keeps everything to the end of the recording
    keep = (sec >= chunk_start) & (is_last | (sec < chunk_end))
    columns = {
        str(name): df[name].to_numpy(dtype=float)[keep]
        for name in df.columns
        if name != "sec"
    }
    return TimeSeries(sec[keep], columns, measure.attrs)

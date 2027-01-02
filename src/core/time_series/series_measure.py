from abc import ABC, abstractmethod

import numpy as np
import pandas as pd
import phonlab as phon

from res.constants import TIME_SERIES_MARGIN_SEC


class SeriesMeasure(ABC):
    """A measurement over time that can be made a chunk of a recording at a time
    (formants, f0, ...). TrackTimeSeries does the chunking; a measure only says how
    to measure a stretch of audio."""

    @property
    @abstractmethod
    def step_sec(self) -> float:
        """The time between frames. Chunks start on whole steps, so frames from
        different chunks fall on one grid."""

    @property
    def margin_sec(self) -> float:
        """The audio to analyze each side of a chunk, so its edge frames have all
        the context they need (the analysis window, any smoothing over time). Half
        seconds are whole numbers of samples at any rate phonlab resamples to."""
        return TIME_SERIES_MARGIN_SEC

    @property
    def attrs(self) -> dict[str, float]:
        """Facts about the whole measurement to keep with it (TimeSeries.attrs)"""
        return {}

    def prep_audio(self, x: np.ndarray, fs: int) -> np.ndarray:
        """Recording `x` as it is to be cut into chunks. It is scaled, and its
        polarity set, once as a whole: a phonlab function left to scale each chunk
        (its `scale` not None) would give each a level of its own."""
        prepped, _ = phon.prep_audio(x, fs, target_fs=None, fix_polarity=True)
        return prepped

    def prepare(self, x: np.ndarray, fs: int) -> "SeriesMeasure":
        """This measure as set up from the whole recording, `x` from prep_audio():
        an LPC order chosen once, say, so every chunk is measured the same way"""
        return self

    @abstractmethod
    def measure(self, x: np.ndarray, fs: int) -> pd.DataFrame:
        """Measure `x`, part of the audio from prep_audio(): a `sec` column,
        the time of each frame from the start of `x`, and a column per measurement"""

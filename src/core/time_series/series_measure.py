from abc import ABC, abstractmethod

import numpy as np
import pandas as pd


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
        the context they need (the analysis window, any smoothing over time)"""
        return 0.0

    @property
    def attrs(self) -> dict[str, float]:
        """Facts about the whole measurement to keep with it (TimeSeries.attrs)"""
        return {}

    def prepare(self, x: np.ndarray, fs: int, first: np.ndarray) -> "SeriesMeasure":
        """This measure as set up for recording `x`, whose first chunk measured
        (the part being looked at) is `first`: an LPC order chosen once from it,
        say, or the loudest sample of the whole recording, so every chunk is
        measured the same way"""
        return self

    @abstractmethod
    def measure(self, x: np.ndarray, fs: int) -> pd.DataFrame:
        """Measure audio `x`: a `sec` column, the time of each frame from the start
        of `x`, and a column per measurement"""

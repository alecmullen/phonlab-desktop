from dataclasses import dataclass

import numpy as np
import pandas as pd

from core.time_series.series_measure import SeriesMeasure
from core.track_formants.entity.formant_method import FormantMethod
from core.track_formants.entity.formant_options import FormantOptions
from core.track_formants.measure_formants import (
    FORMANT_COLUMNS,
    ORDER_METHODS,
    measure_formants,
    with_chosen_order,
)
from res.constants import FORMANT_CHUNK_OVERLAP_SEC, FORMANT_STEP_SEC


@dataclass(frozen=True)
class FormantMeasure(SeriesMeasure):
    """Formant tracking, for TrackTimeSeries: columns F1-F4 in Hz, and in
    `attrs["order"]` the LPC order used (none for a method without one)"""

    options: FormantOptions

    @property
    def step_sec(self) -> float:
        # IFC always measures every 10 ms; the other methods take the step
        if self.options.method is FormantMethod.IFC:
            return FORMANT_STEP_SEC
        return self.options.step

    @property
    def margin_sec(self) -> float:
        return FORMANT_CHUNK_OVERLAP_SEC

    @property
    def attrs(self) -> dict[str, float]:
        if self.options.method not in ORDER_METHODS:
            return {}
        return {"order": max(self.options.order, 0)}

    def prepare(self, x: np.ndarray, fs: int, first: np.ndarray) -> "FormantMeasure":
        """An automatic LPC order is chosen from the first chunk, the part of the
        recording being looked at, and used for every chunk"""
        return FormantMeasure(with_chosen_order(first, fs, self.options))

    def measure(self, x: np.ndarray, fs: int) -> pd.DataFrame:
        return measure_formants(x, fs, self.options)[["sec", *FORMANT_COLUMNS]]

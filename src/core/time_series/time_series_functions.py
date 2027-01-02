from collections.abc import Callable, Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd
import phonlab as phon

from core.time_series.entity.series_setting import SeriesSetting
from res.constants import (
    CPP_F0_MIN_HZ,
    CPP_LENGTH_SEC,
    CPP_SMOOTHED_STEP_SEC,
    F0_MAX_HZ,
    F0_MIN_HZ,
    F0_STEP_SEC,
)

Settings = Mapping[str, float]


@dataclass(frozen=True)
class SeriesFunction:
    """A phonlab function that measures audio over time. `run` takes (samples, fs,
    settings), the samples being part of a recording already scaled as a whole (so
    phonlab is given `scale=None`), and returns a DataFrame with a `sec` column and a
    column per measurement. `settings` describe what it can be asked; `ranges` name
    pairs of them (low, high) put in order if given the wrong way round;
    `default_columns` are the columns shown first."""

    run: Callable[[np.ndarray, int, Settings], pd.DataFrame]
    settings: tuple[SeriesSetting, ...] = ()
    ranges: tuple[tuple[str, str], ...] = ()
    default_columns: tuple[str, ...] = ()
    # The time between frames, for the settings given
    frame_step: Callable[[Settings], float] = lambda s: s.get("step", F0_STEP_SEC)

    def complete(self, values: Settings) -> dict[str, float]:
        """Every setting: those in `values` the function has, as its type and within
        its limits, and the default for the rest"""
        done: dict[str, float] = {}
        for setting in self.settings:
            value = values.get(setting.name, setting.default)
            if isinstance(setting.default, bool):
                done[setting.name] = bool(value)
                continue
            if setting.minimum < setting.maximum:
                value = min(max(value, setting.minimum), setting.maximum)
            done[setting.name] = (
                round(value) if isinstance(setting.default, int) else float(value)
            )
        for low, high in self.ranges:
            done[low], done[high] = sorted((done[low], done[high]))
        return done


# The phonlab functions a time-series pane can show, by name
TIME_SERIES_FUNCTIONS: dict[str, SeriesFunction] = {
    "get_f0": SeriesFunction(
        run=lambda x, fs, s: phon.get_f0(
            x, fs, f0_range=[s["f0_min"], s["f0_max"]], step=s["step"], scale=None
        ),
        settings=(
            SeriesSetting("f0_min", "Lowest f0", F0_MIN_HZ, 20, 1000, "Hz"),
            SeriesSetting("f0_max", "Highest f0", F0_MAX_HZ, 40, 2000, "Hz"),
            SeriesSetting("step", "Step", F0_STEP_SEC, 0.001, 0.05, "ms", 1000, 1),
        ),
        ranges=(("f0_min", "f0_max"),),
        default_columns=("f0",),
    ),
    "CPP": SeriesFunction(
        run=lambda x, fs, s: phon.CPP(
            x,
            fs,
            smooth=s["smooth"],
            norm=s["norm"],
            f0_range=[s["f0_min"], s["f0_max"]],
            length=s["length"],
            step=s["step"],
            scale=None,
        ),
        settings=(
            SeriesSetting("f0_min", "Lowest f0", CPP_F0_MIN_HZ, 20, 1000, "Hz"),
            SeriesSetting("f0_max", "Highest f0", F0_MAX_HZ, 40, 2000, "Hz"),
            SeriesSetting("length", "Window", CPP_LENGTH_SEC, 0.01, 0.1, "ms", 1000, 1),
            SeriesSetting(
                "step", "Step if not smoothed", F0_STEP_SEC, 0.001, 0.05, "ms", 1000, 1
            ),
            SeriesSetting("smooth", "Smoothing (frames)", 2.0, 0.0, 10.0, decimals=1),
            SeriesSetting("norm", "Normalize for level", True),
        ),
        ranges=(("f0_min", "f0_max"),),
        default_columns=("cpp",),
        # Smoothing in time works on 2 ms frames, whatever step is asked for
        frame_step=lambda s: CPP_SMOOTHED_STEP_SEC if s["smooth"] else s["step"],
    ),
}

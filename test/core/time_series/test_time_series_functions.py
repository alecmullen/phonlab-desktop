import pandas as pd

from core.time_series.entity.series_setting import SeriesSetting
from core.time_series.time_series_functions import (
    TIME_SERIES_FUNCTIONS,
    SeriesFunction,
)

FUNCTION = SeriesFunction(
    run=lambda x, fs, s: pd.DataFrame({"sec": []}),
    settings=(
        SeriesSetting("low", "Low", 50, 0, 1000),
        SeriesSetting("high", "High", 500, 0, 1000),
        SeriesSetting("step", "Step", 0.005, 0.001, 0.05),
        SeriesSetting("norm", "Normalize", True),
    ),
    ranges=(("low", "high"),),
)


def test_settings_not_given_are_the_defaults():
    assert FUNCTION.complete({"low": 75}) == {
        "low": 75,
        "high": 500,
        "step": 0.005,
        "norm": True,
    }


def test_settings_are_kept_within_their_limits_and_types():
    done = FUNCTION.complete({"low": -5, "high": 80.6, "step": 1, "norm": 0})

    assert done == {"low": 0, "high": 81, "step": 0.05, "norm": False}
    assert isinstance(done["high"], int) and isinstance(done["step"], float)


def test_a_range_given_the_wrong_way_round_is_put_right():
    done = FUNCTION.complete({"low": 300, "high": 80})

    assert (done["low"], done["high"]) == (80, 300)


def test_settings_a_function_does_not_have_are_dropped():
    assert "bogus" not in FUNCTION.complete({"bogus": 1})


def test_get_f0_is_described_with_its_pitch_range_and_step():
    get_f0 = TIME_SERIES_FUNCTIONS["get_f0"]

    assert [s.name for s in get_f0.settings] == ["f0_min", "f0_max", "step"]
    assert get_f0.complete({}) == {"f0_min": 63, "f0_max": 400, "step": 0.005}
    assert get_f0.default_columns == ("f0",)


def test_cpp_is_described():
    cpp = TIME_SERIES_FUNCTIONS["CPP"]
    settings = cpp.complete({})

    assert cpp.default_columns == ("cpp",)
    assert settings["length"] == 0.06
    # Smoothed, it measures every 2 ms whatever step is asked for
    assert cpp.frame_step(settings) == 0.002
    assert cpp.frame_step(settings | {"smooth": 0.0}) == settings["step"]

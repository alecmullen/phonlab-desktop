"""Formants from phonlab itself, with nothing faked: a change in what its functions
take or return shows up here"""

import numpy as np
import pytest
from scipy.signal import lfilter

import core.time_series.track_time_series as track_time_series_module
from core.time_series.entity.time_series import TimeSeries
from core.time_series.track_time_series import TrackTimeSeries
from core.track_formants.entity.formant_method import FormantMethod
from core.track_formants.entity.formant_options import FormantOptions
from core.track_formants.formant_measure import FormantMeasure

FS = 16000
FORMANTS = (500, 1500, 2500, 3500)


@pytest.fixture(scope="module")
def vowel() -> np.ndarray:
    """Six seconds of a synthetic vowel, much quieter in the middle two"""
    n = 6 * FS
    f0 = 200 + 20 * np.sin(2 * np.pi * 0.7 * np.arange(n) / FS)
    x = np.diff(np.floor(np.cumsum(f0) / FS), prepend=0.0)
    x = lfilter([1], [1, -0.95], x)
    for formant in FORMANTS:
        r = np.exp(-np.pi * 80 / FS)
        x = lfilter([1], [1, -2 * r * np.cos(2 * np.pi * formant / FS), r * r], x)
    x = x / np.max(np.abs(x)) + np.random.default_rng(0).normal(0, 1e-4, n)
    x[2 * FS : 4 * FS] *= 0.1
    return x


def track(x: np.ndarray, options: FormantOptions) -> TimeSeries:
    first, *rest = TrackTimeSeries()(x, FS, FormantMeasure(options))
    for series in rest:
        first = first.merged_with(series)
    return first


# Not TVLP: it times the glottal closures from each chunk's own audio, so its formants
# can differ a little between chunks and the whole recording
@pytest.mark.parametrize(
    "method", [m for m in FormantMethod if m != FormantMethod.TVLP]
)
def test_chunks_give_the_formants_of_the_whole_recording(
    vowel: np.ndarray, method: FormantMethod, monkeypatch: pytest.MonkeyPatch
):
    options = FormantOptions(method)
    whole = track(vowel, options)
    monkeypatch.setattr(track_time_series_module, "TIME_SERIES_CHUNK_SEC", 2)

    chunked = track(vowel, options)

    np.testing.assert_allclose(chunked.sec, whole.sec, atol=1e-6)
    for name in whole.names:
        difference = np.abs(chunked.columns[name] - whole.columns[name])
        # a frame next to a cut can find a formant that the other does not
        assert np.nanpercentile(difference, 95) < 1, name


@pytest.mark.parametrize(
    "method", [FormantMethod.LPC, FormantMethod.RLPC, FormantMethod.TVLP]
)
def test_an_automatic_order_is_a_number_phonlab_can_use(
    vowel: np.ndarray, method: FormantMethod
):
    series = track(
        vowel[: 2 * FS],
        FormantOptions(method, length=0.1 if method is FormantMethod.TVLP else 0.03),
    )

    assert series.attrs["order"] >= 6
    assert np.nanmedian(series.columns["F1"]) == pytest.approx(500, abs=60)

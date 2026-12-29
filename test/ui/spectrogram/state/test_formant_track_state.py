import numpy as np

from core.time_series.entity.time_series import TimeSeries
from ui.spectrogram.state.formant_track_state import to_formant_track_state


def test_to_formant_track_state_copies_times_and_formants():
    formants = np.arange(8, dtype=float).reshape(2, 4)
    columns = {f"F{n}": formants[:, n - 1] for n in range(1, 5)}
    track = TimeSeries(np.array([2.51, 2.52]), columns)

    state = to_formant_track_state(track)

    np.testing.assert_array_equal(state.sec, [2.51, 2.52])
    np.testing.assert_array_equal(state.formants, formants)


def test_a_formant_not_tracked_is_blank():
    track = TimeSeries(np.array([1.0]), {"F1": np.array([500.0])})

    state = to_formant_track_state(track)

    assert state.formants.shape == (1, 4)
    assert state.formants[0, 0] == 500 and np.isnan(state.formants[0, 1:]).all()


def test_no_formants_give_no_dots():
    assert to_formant_track_state(TimeSeries()).formants.shape == (0, 4)

import numpy as np
import pytest
from support.job_manager import FakeJobManager
from support.view_models import make_time_series_view_model

from ui.time_series.state.time_series_state import TimeSeriesSourceState
from ui.time_series.time_series_view_model import COMPUTE_KEY, TimeSeriesViewModel

FS = 16000
GET_F0 = TimeSeriesSourceState("get_f0")


def tone() -> np.ndarray:
    t = np.arange(FS) / FS
    return np.sin(2 * np.pi * 150 * t) * np.hanning(FS)


def run_job(view_model: TimeSeriesViewModel):
    job = view_model.job_managers[COMPUTE_KEY].jobs[-1]
    job.on_success(next(job.task))


@pytest.fixture(autouse=True)
def fake_jobs(fake_job_manager: type[FakeJobManager]):
    pass


def test_choosing_get_f0_shows_its_f0(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.set_audio(tone(), FS)

    view_model.choose_source(GET_F0)
    assert view_model.state.is_loading
    run_job(view_model)

    assert not view_model.state.is_loading
    assert [trace.name for trace in view_model.state.traces] == ["f0"]
    assert view_model.status_text(0.5).startswith("f0: 1")


def test_a_source_chosen_before_the_audio_is_computed_when_it_comes(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()

    view_model.choose_source(GET_F0)
    assert view_model.state.is_loading
    assert COMPUTE_KEY not in view_model.job_managers

    view_model.set_audio(tone(), FS)
    run_job(view_model)

    assert [trace.name for trace in view_model.state.traces] == ["f0"]


def test_new_audio_is_measured_again_but_the_same_audio_is_not(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()
    x = tone()
    view_model.set_audio(x, FS)
    view_model.choose_source(GET_F0)
    jobs = view_model.job_managers[COMPUTE_KEY].jobs

    view_model.set_audio(x, FS)
    assert len(jobs) == 1

    view_model.set_audio(x.copy(), FS)
    assert len(jobs) == 2


def test_results_for_a_source_no_longer_chosen_are_dropped(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.set_audio(tone(), FS)
    view_model.choose_source(GET_F0)
    first = view_model.job_managers[COMPUTE_KEY].jobs[-1]
    other = TimeSeriesSourceState("get_f0", f0_min=100)

    view_model.choose_source(other)
    first.on_success(next(first.task))

    assert view_model.state.source == other
    assert view_model.state.is_loading


def test_an_error_is_shown(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.set_audio(tone(), FS)
    view_model.choose_source(GET_F0)

    view_model.job_managers[COMPUTE_KEY].jobs[-1].on_error(ValueError("too short"))

    assert view_model.state.error == "too short"
    assert view_model.state.source == GET_F0


def test_status_text_is_empty_without_data(qtbot):  # noqa: ANN001
    assert make_time_series_view_model().status_text(0.5) == ""


def computed_view_model() -> TimeSeriesViewModel:
    view_model = make_time_series_view_model()
    view_model.set_audio(tone(), FS)
    view_model.choose_source(GET_F0)
    run_job(view_model)
    return view_model


def test_every_column_of_the_source_is_available(qtbot):  # noqa: ANN001
    assert computed_view_model().state.available == ("f0", "rms", "c", "HNR")


def test_set_columns_shows_them_in_the_sources_order(qtbot):  # noqa: ANN001
    view_model = computed_view_model()

    view_model.set_columns(["HNR", "f0", "nonesuch"])

    assert [trace.name for trace in view_model.state.traces] == ["f0", "HNR"]
    assert view_model.status_text(0.5).startswith("f0: 1")
    assert "HNR: " in view_model.status_text(0.5)


def test_measuring_again_keeps_the_columns_chosen(qtbot):  # noqa: ANN001
    view_model = computed_view_model()
    view_model.set_columns(["rms"])

    view_model.choose_source(TimeSeriesSourceState("get_f0", step=0.01))
    run_job(view_model)

    assert [trace.name for trace in view_model.state.traces] == ["rms"]


def test_voiced_frames_only_measures_again_and_keeps_the_columns(qtbot):  # noqa: ANN001
    view_model = computed_view_model()
    view_model.set_columns(["f0", "HNR"])
    voiced_before = np.isfinite(view_model.state.traces[0].values).sum()

    view_model.set_voiced_only(True)
    assert view_model.state.is_loading
    assert view_model.state.source == TimeSeriesSourceState("get_f0", voiced_only=True)
    run_job(view_model)

    assert [trace.name for trace in view_model.state.traces] == ["f0", "HNR"]
    assert np.isfinite(view_model.state.traces[0].values).sum() < voiced_before


def test_voiced_frames_only_unchanged_does_nothing(qtbot):  # noqa: ANN001
    view_model = computed_view_model()
    jobs = len(view_model.job_managers[COMPUTE_KEY].jobs)

    view_model.set_voiced_only(False)

    assert len(view_model.job_managers[COMPUTE_KEY].jobs) == jobs
    assert not view_model.state.is_loading

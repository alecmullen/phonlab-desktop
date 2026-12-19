from dataclasses import replace

import numpy as np
import pytest
from support.job_manager import FakeJobManager
from support.view_models import make_time_series_view_model

from core.time_series.entity.series_format import SeriesFormat
from core.time_series.entity.time_series_file import TimeSeriesFile
from ui.time_series.state.time_series_state import (
    TimeSeriesExported,
    TimeSeriesFileState,
    TimeSeriesPlanEntry,
    TimeSeriesSourceChosen,
    TimeSeriesSourceState,
)
from ui.time_series.time_series_view_model import COMPUTE_KEY, TimeSeriesViewModel

FS = 16000
# get_f0 with every setting, as a pane keeps it
F0_SETTINGS = {"f0_min": 63, "f0_max": 400, "step": 0.005}
GET_F0 = TimeSeriesSourceState("get_f0", settings=F0_SETTINGS)


def tone() -> np.ndarray:
    t = np.arange(FS) / FS
    return np.sin(2 * np.pi * 150 * t) * np.hanning(FS)


def run_job(view_model: TimeSeriesViewModel):
    """Measure every chunk, then end the job"""
    manager = view_model.job_managers[COMPUTE_KEY]
    job = manager.jobs[-1]
    for chunk in job.task:
        job.on_success(chunk)
    manager.signals.finished.emit()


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
    first = view_model.job_managers[COMPUTE_KEY]

    view_model.set_audio(x, FS)
    assert view_model.job_managers[COMPUTE_KEY] is first

    view_model.set_audio(x.copy(), FS)
    assert first.quit_called
    assert len(view_model.job_managers[COMPUTE_KEY].jobs) == 1


def test_results_for_a_source_no_longer_chosen_are_dropped(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.set_audio(tone(), FS)
    view_model.choose_source(GET_F0)
    first = view_model.job_managers[COMPUTE_KEY].jobs[-1]
    other = TimeSeriesSourceState("get_f0", settings=F0_SETTINGS | {"f0_min": 100})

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

    view_model.choose_source(
        TimeSeriesSourceState("get_f0", settings=F0_SETTINGS | {"step": 0.01})
    )
    run_job(view_model)

    assert [trace.name for trace in view_model.state.traces] == ["rms"]


def test_voiced_frames_only_measures_again_and_keeps_the_columns(qtbot):  # noqa: ANN001
    view_model = computed_view_model()
    view_model.set_columns(["f0", "HNR"])
    voiced_before = np.isfinite(view_model.state.traces[0].values).sum()

    view_model.set_voiced_only(True)
    assert view_model.state.is_loading
    assert view_model.state.source == replace(GET_F0, voiced_only=True)
    run_job(view_model)

    assert [trace.name for trace in view_model.state.traces] == ["f0", "HNR"]
    assert np.isfinite(view_model.state.traces[0].values).sum() < voiced_before


def test_voiced_frames_only_unchanged_does_nothing(qtbot):  # noqa: ANN001
    view_model = computed_view_model()

    view_model.set_voiced_only(False)

    assert COMPUTE_KEY not in view_model.job_managers
    assert not view_model.state.is_loading


def test_the_default_export_path_is_the_recordings_name_beside_it(qtbot):  # noqa: ANN001
    view_model = computed_view_model()
    view_model.set_recording("/rec/s01.wav", {})

    assert view_model.default_export_path() == "/rec/s01.csv"


def test_the_default_export_path_is_in_the_folder_last_used(qtbot):  # noqa: ANN001
    view_model = computed_view_model()
    view_model.set_recording("/rec/s01.wav", {"get_f0": "/out/f0"})

    assert view_model.default_export_path() == "/out/f0/s01.csv"


def test_export_writes_the_data_and_tells_of_a_new_folder(qtbot, tmp_path):  # noqa: ANN001
    view_model = computed_view_model()
    view_model.set_recording("/rec/s01.wav", {})
    emitted = []
    view_model.subscribe(emitted.append)
    path = tmp_path / "s01.csv"

    view_model.export_csv(str(path))

    assert path.read_text().startswith("sec,f0,rms,c,HNR\n")
    assert emitted == [TimeSeriesExported("get_f0", str(tmp_path))]

    view_model.set_recording("/rec/s01.wav", {"get_f0": str(tmp_path)})
    emitted.clear()
    view_model.export_csv(str(path))

    assert emitted == []


def write_track(tmp_path) -> str:  # noqa: ANN001
    path = tmp_path / "s1_f0.txt"
    path.write_text("100 0.0\n110 0.5\n120 0.9\n")
    return str(path)


def test_a_file_source_is_read_and_its_first_column_shown(qtbot, tmp_path):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.set_audio(tone(), FS)  # 1 s, too short for col1 to be the time
    path = write_track(tmp_path)

    view_model.choose_source(TimeSeriesSourceState("", path))

    assert not view_model.state.is_loading
    assert (
        view_model.state.source is not None
        and view_model.state.source.label == "s1_f0.txt"
    )
    assert view_model.state.available == ("col1",)  # col2 is the time
    assert view_model.series.sec.tolist() == [0.0, 0.5, 0.9]


def test_a_project_file_is_read_as_the_project_says(qtbot, tmp_path):  # noqa: ANN001
    view_model = make_time_series_view_model()
    path = write_track(tmp_path)
    view_model.files = {
        path: TimeSeriesFile("pitch", path, SeriesFormat(" ", 0, ("f0", "t"), 1))
    }

    assert view_model.data_files() == [TimeSeriesFileState("pitch", path)]
    view_model.choose_source(TimeSeriesSourceState("pitch", path))

    assert [trace.name for trace in view_model.state.traces] == ["f0"]


def test_a_file_that_cannot_be_read_says_why(qtbot, tmp_path):  # noqa: ANN001
    view_model = make_time_series_view_model()

    view_model.choose_source(TimeSeriesSourceState("", str(tmp_path / "missing.txt")))

    assert view_model.state.error


def test_a_files_voiceless_frames_are_found_in_the_audio(qtbot, tmp_path):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.set_audio(tone(), FS)
    source = TimeSeriesSourceState("", write_track(tmp_path), voiced_only=True)

    view_model.choose_source(source)
    assert view_model.state.is_loading
    run_job(view_model)

    assert view_model.state.source == source
    assert len(view_model.state.traces[0].values) == 3


def test_new_audio_does_not_read_a_file_again(qtbot, tmp_path):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.choose_source(TimeSeriesSourceState("", write_track(tmp_path)))
    emitted = []
    view_model.subscribe(emitted.append)

    view_model.set_audio(tone(), FS)

    assert emitted == []


def chosen_by_user(view_model: TimeSeriesViewModel) -> list[object]:
    told: list[object] = []
    view_model.subscribe(
        lambda state: (
            told.append(state) if isinstance(state, TimeSeriesSourceChosen) else None
        )
    )
    return told


def test_a_users_choice_is_told_once_its_data_comes(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.set_audio(tone(), FS)
    told = chosen_by_user(view_model)

    view_model.choose_source(GET_F0)
    assert told == []
    run_job(view_model)

    assert told == [TimeSeriesSourceChosen()]
    assert view_model.plan_entry() == TimeSeriesPlanEntry(GET_F0, False, ("f0",))


def test_a_function_entry_gives_the_same_settings_and_columns(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.set_audio(tone(), FS)
    told = chosen_by_user(view_model)
    source = TimeSeriesSourceState("get_f0", settings=F0_SETTINGS | {"step": 0.01})

    view_model.apply_plan_entry(TimeSeriesPlanEntry(source, False, ("rms", "HNR")))
    run_job(view_model)

    assert view_model.state.source == source
    assert [trace.name for trace in view_model.state.traces] == ["rms", "HNR"]
    assert told == []  # not the user's choice


def test_a_file_entry_gives_this_recordings_file_of_the_kind(qtbot, tmp_path):  # noqa: ANN001
    view_model = make_time_series_view_model()
    path = write_track(tmp_path)
    view_model.files = {path: TimeSeriesFile("pitch", path)}
    entry = TimeSeriesPlanEntry(TimeSeriesSourceState("pitch"), True, ())

    view_model.apply_plan_entry(entry)

    assert view_model.state.source == TimeSeriesSourceState("pitch", path)
    assert view_model.plan_entry() == TimeSeriesPlanEntry(
        TimeSeriesSourceState("pitch"), True, tuple(view_model.shown)
    )


def test_a_file_entry_of_a_kind_the_recording_lacks_leaves_the_pane_empty(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.files = {}

    view_model.apply_plan_entry(
        TimeSeriesPlanEntry(TimeSeriesSourceState("pitch"), True, ())
    )

    assert view_model.state.source is None


def test_a_file_from_outside_the_project_is_no_entry(qtbot, tmp_path):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.choose_source(TimeSeriesSourceState("", write_track(tmp_path)))

    assert view_model.plan_entry() is None


def test_a_functions_settings_are_completed_and_put_right(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()

    view_model.choose_source(
        TimeSeriesSourceState("get_f0", settings={"f0_min": 300, "f0_max": 80})
    )

    assert view_model.state.source is not None
    assert view_model.state.source.settings == F0_SETTINGS | {
        "f0_min": 80,
        "f0_max": 300,
    }


def test_a_function_unknown_says_so(qtbot):  # noqa: ANN001
    view_model = make_time_series_view_model()

    view_model.choose_source(TimeSeriesSourceState("nonesuch"))

    assert view_model.state.error == "No such phonlab function: nonesuch"


def test_each_chunk_is_shown_as_it_comes_and_export_waits_for_all(qtbot, tmp_path):  # noqa: ANN001
    view_model = make_time_series_view_model()
    view_model.set_audio(np.tile(tone(), 40), FS)  # 40 s: two chunks
    view_model.set_window_start(35.0)
    view_model.choose_source(GET_F0)
    manager = view_model.job_managers[COMPUTE_KEY]
    job = manager.jobs[-1]
    path = tmp_path / "f0.csv"

    job.on_success(next(job.task))

    assert view_model.state.is_loading
    assert view_model.state.traces  # the window's chunk, drawn
    assert view_model.series.sec[0] >= 29  # measured from the window first
    view_model.export_csv(str(path))
    assert not path.exists()

    for chunk in job.task:
        job.on_success(chunk)
    manager.signals.finished.emit()
    view_model.export_csv(str(path))

    assert not view_model.state.is_loading
    assert view_model.series.sec[0] < 1
    assert path.exists()

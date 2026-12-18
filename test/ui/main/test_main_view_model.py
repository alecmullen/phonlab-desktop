from pathlib import Path

import pytest
from support.annotation_repository import SeedableAnnotationRepository
from support.job_manager import FakeJobManager
from support.mocks import mock_use_case
from support.textgrid import write_simple_textgrid
from support.view_models import make_main_view_model

from core.settings.app_settings import settings
from core.settings.entity.tier_layout import TierLayout
from core.settings.export_folders import LoadExportFolders, SaveExportFolders
from core.settings.formant_layout import LoadFormantLayout, SaveFormantLayout
from core.settings.load_display_plan import LoadDisplayPlan
from core.settings.load_tier_layout import LoadTierLayout
from core.settings.save_display_plan import SaveDisplayPlan
from core.settings.save_tier_layout import SaveTierLayout
from core.settings.time_series_plan import LoadTimeSeriesPlan, SaveTimeSeriesPlan
from core.track_formants.warm_up_formants import WarmUpFormantTracking
from ui.document.state.plot_layout_state import PlotType
from ui.main.main_view_model import MainViewModel
from ui.main.state.openable_file import OpenableFile
from ui.main.state.project_import_state import ImportStageState, ProjectImportState
from ui.spectrogram.state.formant_settings import from_formant_dict
from ui.time_series.state.time_series_state import (
    TimeSeriesPlanEntry,
    TimeSeriesSourceState,
    to_plan_dict,
)


def test_dir_path_defaults_to_none():
    assert make_main_view_model().dir_path is None


def test_set_dir_path_stores_path():
    view_model = make_main_view_model()

    view_model.set_dir_path("/some/dir")

    assert view_model.dir_path == "/some/dir"


def test_init_toml_raises_without_dir_path():
    with pytest.raises(ValueError):
        make_main_view_model().init_toml()


def test_init_toml_creates_phonlab_toml_in_dir(tmp_path: Path):
    view_model = make_main_view_model()
    view_model.set_dir_path(str(tmp_path))

    view_model.init_toml()

    assert (tmp_path / "phonlab.toml").is_file()


def test_display_plan_defaults_to_waveform():
    assert make_main_view_model().display_plan == (PlotType.WAVEFORM,)


def test_set_display_plan_updates_app_settings():
    view_model = make_main_view_model()

    view_model.set_display_plan({PlotType.ANNOTATION, PlotType.SPECTROGRAM})

    assert settings.display_plan == ["spectrogram", "annotation"]
    assert view_model.display_plan == (PlotType.SPECTROGRAM, PlotType.ANNOTATION)


def test_set_display_plan_is_not_written_anywhere():
    save = mock_use_case(SaveDisplayPlan)
    view_model = make_main_view_model(save_display_plan=save)

    view_model.set_display_plan({PlotType.SPECTROGRAM})

    save.assert_not_called()


def test_opening_project_uses_its_saved_plan():
    load = mock_use_case(LoadDisplayPlan)
    load.return_value = ["annotation"]
    view_model = make_main_view_model(load_display_plan=load)

    view_model.set_dir_path("/some/dir")

    assert load.call_args.args == ("/some/dir",)
    assert view_model.display_plan == (PlotType.ANNOTATION,)


def test_opening_project_without_plan_keeps_current_plan():
    view_model = make_main_view_model()  # its load returns None
    view_model.set_display_plan({PlotType.SPECTROGRAM})

    view_model.set_dir_path("/some/dir")

    assert view_model.display_plan == (PlotType.SPECTROGRAM,)


def test_closing_project_keeps_current_plan():
    load = mock_use_case(LoadDisplayPlan)
    load.return_value = ["annotation"]
    view_model = make_main_view_model(load_display_plan=load)
    view_model.set_dir_path("/some/dir")

    view_model.set_dir_path(None)

    assert view_model.display_plan == (PlotType.ANNOTATION,)


def test_save_window_layout_saves_current_plan_to_project():
    save = mock_use_case(SaveDisplayPlan)
    view_model = make_main_view_model(save_display_plan=save)
    view_model.set_dir_path("/some/dir")
    view_model.set_display_plan({PlotType.WAVEFORM, PlotType.SPECTROGRAM})

    view_model.save_window_layout()

    assert save.call_args.args == (["waveform", "spectrogram"], "/some/dir")


def test_opening_project_uses_its_saved_tier_layout():
    load = mock_use_case(LoadTierLayout)
    load.return_value = TierLayout(["phone"], ["word", "tone"])
    view_model = make_main_view_model(load_tier_layout=load)

    view_model.set_dir_path("/some/dir")

    assert load.call_args.args == ("/some/dir",)
    assert view_model.hidden_tiers == ["phone"]
    assert view_model.tier_order == ["word", "tone"]


def test_opening_project_without_a_tier_layout_shows_every_tier():
    view_model = make_main_view_model()  # its load returns an empty layout
    view_model.set_tier_display(["tier from another project"], ["another"])

    view_model.set_dir_path("/some/dir")

    assert view_model.hidden_tiers == []
    assert view_model.tier_order == []


def test_closing_project_keeps_current_tier_layout():
    load = mock_use_case(LoadTierLayout)
    load.return_value = TierLayout(["phone"], ["word"])
    view_model = make_main_view_model(load_tier_layout=load)
    view_model.set_dir_path("/some/dir")

    view_model.set_dir_path(None)

    assert view_model.hidden_tiers == ["phone"]
    assert view_model.tier_order == ["word"]


def test_set_tier_display_is_not_written_anywhere():
    save = mock_use_case(SaveTierLayout)
    view_model = make_main_view_model(save_tier_layout=save)

    view_model.set_tier_display(["phone"], ["word"])

    save.assert_not_called()


def test_save_window_layout_saves_tier_layout_to_project():
    save = mock_use_case(SaveTierLayout)
    view_model = make_main_view_model(save_tier_layout=save)
    view_model.set_dir_path("/some/dir")
    view_model.set_tier_display(["phone"], ["word"])

    view_model.save_window_layout()

    assert save.call_args.args == (TierLayout(["phone"], ["word"]), "/some/dir")


def test_save_window_layout_raises_without_a_project():
    with pytest.raises(ValueError):
        make_main_view_model().save_window_layout()


def run_import_job(view_model: MainViewModel):
    """Runs the recorded import job synchronously, as the worker thread would"""
    job = view_model.job_managers["project_import"].jobs[0]
    for result in job.task:
        job.on_success(result)


def test_is_new_project_until_database_exists(tmp_path: Path):
    view_model = make_main_view_model()
    view_model.set_dir_path(str(tmp_path))
    assert view_model.is_new_project()

    (tmp_path / "phonlab.db").write_bytes(b"")

    assert not view_model.is_new_project()


def test_project_files_pairs_audio_with_textgrid_ignoring_case(tmp_path: Path):
    view_model = make_main_view_model()
    view_model.set_dir_path(str(tmp_path))
    for name in ("a.WAV", "a.textgrid", "b.wav", "notes.txt"):
        (tmp_path / name).write_bytes(b"")

    assert view_model.project_files() == [
        OpenableFile("a", str(tmp_path / "a.WAV"), str(tmp_path / "a.textgrid")),
        OpenableFile("b", str(tmp_path / "b.wav"), None),
    ]


def test_textgrid_for_finds_the_textgrid_of_a_file_stem(tmp_path: Path):
    view_model = make_main_view_model()
    view_model.set_dir_path(str(tmp_path))
    for name in ("a.wav", "a.TextGrid", "b.wav"):
        (tmp_path / name).write_bytes(b"")

    assert view_model.textgrid_for("a") == str(tmp_path / "a.TextGrid")
    assert view_model.textgrid_for("b") is None
    assert view_model.textgrid_for("missing") is None


def test_project_operations_raise_without_dir_path():
    view_model = make_main_view_model()

    for operation in (
        view_model.is_new_project,
        view_model.project_files,
        lambda: view_model.textgrid_for("a"),
        view_model.add_project_files,
        view_model.rebuild_project,
    ):
        with pytest.raises(ValueError):
            operation()


def test_add_project_files_registers_stems_and_reports_progress(
    tmp_path: Path, fake_job_manager: type[FakeJobManager]
):
    repository = SeedableAnnotationRepository()
    view_model = make_main_view_model(repository)
    view_model.set_dir_path(str(tmp_path))
    write_simple_textgrid(tmp_path / "a.TextGrid")
    (tmp_path / "a.wav").write_bytes(b"")
    (tmp_path / "b.wav").write_bytes(b"")
    states: list[ProjectImportState] = []
    view_model.subscribe(states.append)

    view_model.add_project_files()
    run_import_job(view_model)

    assert [(s.stage, s.done, s.total, s.finished) for s in states] == [
        (ImportStageState.SCANNING, 0, 0, False),
        (ImportStageState.REGISTERING, 0, 0, False),
        (ImportStageState.READING, 0, 1, False),
        (ImportStageState.READING, 0, 1, False),
        (ImportStageState.READING, 1, 1, True),
    ]
    assert states[3].current == "a.TextGrid"
    assert states[-1].registered == 2
    assert states[-1].imported == ["a"]
    assert sorted(repository.filenames.values()) == ["a", "b"]


def test_rebuild_project_replaces_database_content(
    tmp_path: Path, fake_job_manager: type[FakeJobManager]
):
    repository = SeedableAnnotationRepository()
    repository.create_annotation("stale")
    view_model = make_main_view_model(repository)
    view_model.set_dir_path(str(tmp_path))
    (tmp_path / "a.wav").write_bytes(b"")
    states: list[ProjectImportState] = []
    view_model.subscribe(states.append)

    view_model.rebuild_project()
    run_import_job(view_model)

    assert states[-1].finished
    assert list(repository.filenames.values()) == ["a"]


def test_import_error_is_reported_as_finished_state(
    tmp_path: Path, fake_job_manager: type[FakeJobManager]
):
    view_model = make_main_view_model()
    view_model.set_dir_path(str(tmp_path))
    states: list[ProjectImportState] = []
    view_model.subscribe(states.append)
    view_model.add_project_files()

    view_model.job_managers["project_import"].jobs[0].on_error(RuntimeError("boom"))

    assert states == [ProjectImportState(finished=True, error="boom")]


def test_warm_up_formant_tracking_runs_the_use_case_once(
    fake_job_manager: type[FakeJobManager],
):
    warm_up = mock_use_case(WarmUpFormantTracking)
    warm_up.return_value = iter([None])
    view_model = make_main_view_model(warm_up_formants=warm_up)

    view_model.warm_up_formant_tracking()
    view_model.warm_up_formant_tracking()

    assert len(view_model.job_managers["warm_up_formants"].jobs) == 1


def test_warm_up_formant_tracking_logs_a_failure_without_raising(
    fake_job_manager: type[FakeJobManager], caplog: pytest.LogCaptureFixture
):
    view_model = make_main_view_model()
    view_model.warm_up_formant_tracking()

    view_model.job_managers["warm_up_formants"].jobs[0].on_error(RuntimeError("boom"))

    assert any("warm-up failed" in record.getMessage() for record in caplog.records)


def test_tier_display_defaults_to_nothing_hidden_and_no_order():
    view_model = make_main_view_model()

    assert view_model.hidden_tiers == []
    assert view_model.tier_order == []


def test_set_tier_display_updates_app_settings():
    view_model = make_main_view_model()

    view_model.set_tier_display(["phone"], ["word", "tone"])

    assert settings.hidden_tiers == ["phone"]
    assert settings.tier_order == ["word", "tone"]
    assert view_model.hidden_tiers == ["phone"]
    assert view_model.tier_order == ["word", "tone"]


def test_set_tier_fonts_updates_app_settings():
    view_model = make_main_view_model()

    view_model.set_tier_fonts({"word": "Charis SIL"})

    assert settings.tier_fonts == {"word": "Charis SIL"}
    assert view_model.tier_fonts == {"word": "Charis SIL"}


def test_opening_project_uses_its_saved_tier_fonts():
    load = mock_use_case(LoadTierLayout)
    load.return_value = TierLayout(tier_fonts={"word": "Charis SIL"})
    view_model = make_main_view_model(load_tier_layout=load)
    view_model.set_tier_fonts({"tier from another project": "Arial Black"})

    view_model.set_dir_path("/some/dir")

    assert view_model.tier_fonts == {"word": "Charis SIL"}


def test_save_window_layout_saves_tier_fonts_to_project():
    save = mock_use_case(SaveTierLayout)
    view_model = make_main_view_model(save_tier_layout=save)
    view_model.set_dir_path("/some/dir")
    view_model.set_tier_fonts({"word": "Charis SIL"})

    view_model.save_window_layout()

    assert save.call_args.args == (
        TierLayout(tier_fonts={"word": "Charis SIL"}),
        "/some/dir",
    )


def test_close_project_closes_its_database_and_forgets_the_directory():
    closed: list[str] = []
    view_model = make_main_view_model(close_project_database=closed.append)
    view_model.set_dir_path("/some/dir")

    view_model.close_project()

    assert closed == ["/some/dir"]
    assert view_model.dir_path is None


def test_close_project_without_a_project_does_nothing():
    closed: list[str] = []
    view_model = make_main_view_model(close_project_database=closed.append)

    view_model.close_project()

    assert closed == []


def test_close_project_keeps_current_tier_layout():
    load = mock_use_case(LoadTierLayout)
    load.return_value = TierLayout(["hidden"], ["a", "b"], {"a": "Arial"})
    view_model = make_main_view_model(load_tier_layout=load)
    view_model.set_dir_path("/some/dir")

    view_model.close_project()

    assert settings.hidden_tiers == ["hidden"]
    assert settings.tier_order == ["a", "b"]


def test_opening_a_project_uses_its_export_folders(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "export_folders", {"get_f0": "/other/project"})
    load = mock_use_case(LoadExportFolders)
    load.return_value = {"get_f0": "/out"}
    view_model = make_main_view_model(load_export_folders=load)

    view_model.set_dir_path("/some/dir")

    assert view_model.export_folders == {"get_f0": "/out"}


def test_an_export_folder_is_remembered_in_the_project(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(settings, "export_folders", {})
    save = mock_use_case(SaveExportFolders)
    view_model = make_main_view_model(save_export_folders=save)
    view_model.set_dir_path("/some/dir")

    view_model.remember_export_folder("get_f0", "/out")

    assert view_model.export_folders == {"get_f0": "/out"}
    assert save.call_args.args == ({"get_f0": "/out"}, "/some/dir")


def test_an_export_folder_outside_a_project_is_not_saved(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(settings, "export_folders", {})
    save = mock_use_case(SaveExportFolders)
    view_model = make_main_view_model(save_export_folders=save)

    view_model.remember_export_folder("get_f0", "/out")

    assert view_model.export_folders == {"get_f0": "/out"}
    save.assert_not_called()


PLAN = (TimeSeriesPlanEntry(TimeSeriesSourceState("get_f0")),)


def test_the_time_series_plan_is_kept_only_in_a_project():
    view_model = make_main_view_model()

    view_model.set_time_series_plan(PLAN)
    assert view_model.time_series_plan == ()

    view_model.set_dir_path("/some/dir")
    view_model.set_time_series_plan(PLAN)
    assert view_model.time_series_plan == PLAN

    view_model.set_dir_path("/another/dir")
    assert view_model.time_series_plan == ()


def test_opening_a_project_starts_from_its_saved_time_series_plan(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(settings, "display_plan", ["waveform"])
    load = mock_use_case(LoadTimeSeriesPlan)
    load.return_value = [{"kind": "function", "name": "get_f0", "columns": ["f0"]}, {}]
    view_model = make_main_view_model(load_time_series_plan=load)

    view_model.set_dir_path("/some/dir")

    assert view_model.time_series_plan == (
        TimeSeriesPlanEntry(TimeSeriesSourceState("get_f0"), False, ("f0",)),
        None,
    )
    # with no display plan saved, a pane is shown for the data
    assert view_model.display_plan == (PlotType.WAVEFORM, PlotType.TIME_SERIES)


def test_a_saved_display_plan_without_panes_is_kept(monkeypatch: pytest.MonkeyPatch):
    load_plan = mock_use_case(LoadDisplayPlan)
    load_plan.return_value = ["waveform"]
    load = mock_use_case(LoadTimeSeriesPlan)
    load.return_value = [{"kind": "file", "name": "pitch"}]
    view_model = make_main_view_model(
        load_display_plan=load_plan, load_time_series_plan=load
    )

    view_model.set_dir_path("/some/dir")

    assert view_model.display_plan == (PlotType.WAVEFORM,)


def test_saving_the_window_layout_saves_the_time_series_plan():
    save = mock_use_case(SaveTimeSeriesPlan)
    view_model = make_main_view_model(save_time_series_plan=save)
    view_model.set_dir_path("/some/dir")
    view_model.set_display_plan(
        (PlotType.WAVEFORM, PlotType.TIME_SERIES, PlotType.TIME_SERIES)
    )
    view_model.set_time_series_plan((None, PLAN[0]))

    view_model.save_window_layout()

    assert save.call_args.args == ([{}, to_plan_dict(PLAN[0])], "/some/dir")


def test_only_the_panes_in_the_display_plan_have_their_sources_saved():
    save = mock_use_case(SaveTimeSeriesPlan)
    view_model = make_main_view_model(save_time_series_plan=save)
    view_model.set_dir_path("/some/dir")
    view_model.set_display_plan((PlotType.WAVEFORM, PlotType.TIME_SERIES))
    view_model.set_time_series_plan((PLAN[0], PLAN[0]))

    view_model.save_window_layout()
    assert save.call_args.args[0] == [to_plan_dict(PLAN[0])]

    view_model.set_display_plan((PlotType.WAVEFORM,))
    view_model.save_window_layout()
    assert save.call_args.args[0] == []


def test_a_projects_saved_formant_tracking_is_loaded_and_saved_again():
    load = mock_use_case(LoadFormantLayout)
    load.return_value = {"method": "lpc"}
    save = mock_use_case(SaveFormantLayout)
    view_model = make_main_view_model(
        load_formant_layout=load, save_formant_layout=save
    )

    view_model.set_dir_path("/some/dir")
    assert view_model.formant_settings == from_formant_dict({"method": "lpc"})

    view_model.set_formant_settings(None)
    view_model.save_window_layout()
    assert save.call_args.args == (None, "/some/dir")

    load.return_value = None
    view_model.set_dir_path("/another/dir")
    assert view_model.formant_settings is None

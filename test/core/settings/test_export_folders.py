import tomllib
from pathlib import Path

from core.settings.export_folders import LoadExportFolders, SaveExportFolders
from core.settings.save_display_plan import SaveDisplayPlan


def test_load_is_empty_without_a_project_file(tmp_path: Path):
    assert LoadExportFolders()(str(tmp_path)) == {}


def test_saved_folders_load_again_and_keep_the_rest_of_the_file(tmp_path: Path):
    SaveDisplayPlan()(["waveform"], str(tmp_path))

    SaveExportFolders()({"get_f0": "/data/f0"}, str(tmp_path))

    assert LoadExportFolders()(str(tmp_path)) == {"get_f0": "/data/f0"}
    with open(tmp_path / "phonlab.toml", "rb") as f:
        assert tomllib.load(f)["display"] == {
            "plan": ["waveform"],
            "export_folders": {"get_f0": "/data/f0"},
        }


def test_load_skips_what_is_not_a_folder(tmp_path: Path):
    (tmp_path / "phonlab.toml").write_text(
        '[display]\nexport_folders = { get_f0 = "/f0", other = 3 }\n'
    )

    assert LoadExportFolders()(str(tmp_path)) == {"get_f0": "/f0"}

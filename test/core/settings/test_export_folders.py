import tomllib
from pathlib import Path

from core.settings.export_folders import LoadExportFolders, SaveExportFolders
from core.settings.save_display_plan import SaveDisplayPlan


def test_load_is_empty_without_a_project_file(tmp_path: Path):
    assert LoadExportFolders()(str(tmp_path)) == {}


def test_saved_folders_load_again_and_keep_the_rest_of_the_file(tmp_path: Path):
    project = tmp_path / "project"
    project.mkdir()
    SaveDisplayPlan()(["waveform"], str(project))
    folders = {
        "get_f0": str(project / "out" / "f0"),
        "pitch": str(tmp_path / "elsewhere"),
    }

    SaveExportFolders()(folders, str(project))

    assert LoadExportFolders()(str(project)) == folders
    with open(project / "phonlab.toml", "rb") as f:
        assert tomllib.load(f)["display"] == {
            "plan": ["waveform"],
            "export_folders": {"get_f0": "out/f0", "pitch": "../elsewhere"},
        }


def test_folders_are_found_where_the_project_has_moved(tmp_path: Path):
    (tmp_path / "old").mkdir()
    SaveExportFolders()({"get_f0": str(tmp_path / "old" / "f0")}, str(tmp_path / "old"))
    (tmp_path / "old").rename(tmp_path / "new")

    assert LoadExportFolders()(str(tmp_path / "new")) == {
        "get_f0": str(tmp_path / "new" / "f0")
    }


def test_load_skips_what_is_not_a_folder(tmp_path: Path):
    (tmp_path / "phonlab.toml").write_text(
        '[display]\nexport_folders = { get_f0 = "/f0", other = 3 }\n'
    )

    assert LoadExportFolders()(str(tmp_path)) == {"get_f0": "/f0"}

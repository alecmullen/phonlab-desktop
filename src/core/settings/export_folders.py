import os
from pathlib import Path

from core.base.use_case_sync import UseCaseSync
from core.settings.display_plan_files import project_file_path
from core.settings.toml_file import read_toml, write_toml_values
from res.constants import DISPLAY_SECTION, EXPORT_FOLDERS_KEY


class LoadExportFolders(UseCaseSync[dict[str, str]]):
    """Where each kind of time-series data was last exported to, as saved in a
    project's file, as absolute paths; empty if it says nothing. A folder saved
    relative to the project is found from where the project is now."""

    def __call__(self, project_dir: str) -> dict[str, str]:
        section = read_toml(project_file_path(project_dir)).get(DISPLAY_SECTION)
        folders = section.get(EXPORT_FOLDERS_KEY) if isinstance(section, dict) else None
        if not isinstance(folders, dict):
            return {}
        return {
            str(kind): os.path.normpath(Path(project_dir, folder))
            for kind, folder in folders.items()
            if isinstance(folder, str)
        }


class SaveExportFolders(UseCaseSync[None]):
    """Saves where each kind of time-series data was last exported to in a project's
    file, keeping its other contents. Folders are saved relative to the project, so
    the project can be moved or shared with them."""

    def __call__(self, folders: dict[str, str], project_dir: str) -> None:
        relative = {
            kind: relative_to(folder, project_dir) for kind, folder in folders.items()
        }
        write_toml_values(
            project_file_path(project_dir),
            DISPLAY_SECTION,
            {EXPORT_FOLDERS_KEY: relative or None},
        )


def relative_to(folder: str, project_dir: str) -> str:
    """`folder` relative to `project_dir`, in "/" form; as it is if it has no path
    relative to it (on another drive)"""
    try:
        return Path(os.path.relpath(folder, project_dir)).as_posix()
    except ValueError:
        return folder

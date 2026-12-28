from core.base.use_case_sync import UseCaseSync
from core.settings.display_plan_files import project_file_path
from core.settings.toml_file import read_toml, write_toml_values
from res.constants import DISPLAY_SECTION, EXPORT_FOLDERS_KEY


class LoadExportFolders(UseCaseSync[dict[str, str]]):
    """Where each kind of time-series data was last exported to, as saved in a
    project's file; empty if it says nothing"""

    def __call__(self, project_dir: str) -> dict[str, str]:
        section = read_toml(project_file_path(project_dir)).get(DISPLAY_SECTION)
        folders = section.get(EXPORT_FOLDERS_KEY) if isinstance(section, dict) else None
        if not isinstance(folders, dict):
            return {}
        return {str(k): v for k, v in folders.items() if isinstance(v, str)}


class SaveExportFolders(UseCaseSync[None]):
    """Saves where each kind of time-series data was last exported to in a project's
    file, keeping its other contents"""

    def __call__(self, folders: dict[str, str], project_dir: str) -> None:
        write_toml_values(
            project_file_path(project_dir),
            DISPLAY_SECTION,
            {EXPORT_FOLDERS_KEY: folders or None},
        )

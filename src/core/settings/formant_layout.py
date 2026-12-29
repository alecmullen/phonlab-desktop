from typing import Any

from core.base.use_case_sync import UseCaseSync
from core.settings.display_plan_files import project_file_path
from core.settings.toml_file import read_toml, write_toml_values
from res.constants import DISPLAY_SECTION, FORMANTS_KEY


class LoadFormantLayout(UseCaseSync[dict[str, Any] | None]):
    """The formant tracking settings saved with a project's window layout, which
    its recordings open tracking formants with; None if formants were not shown"""

    def __call__(self, project_dir: str) -> dict[str, Any] | None:
        section = read_toml(project_file_path(project_dir)).get(DISPLAY_SECTION)
        saved = section.get(FORMANTS_KEY) if isinstance(section, dict) else None
        return saved if isinstance(saved, dict) else None


class SaveFormantLayout(UseCaseSync[None]):
    """Saves the formant tracking settings with a project's window layout, or with
    None that formants are not shown, keeping the rest of its file"""

    def __call__(self, settings: dict[str, Any] | None, project_dir: str) -> None:
        write_toml_values(
            project_file_path(project_dir), DISPLAY_SECTION, {FORMANTS_KEY: settings}
        )

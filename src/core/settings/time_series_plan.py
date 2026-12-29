from typing import Any

from core.base.use_case_sync import UseCaseSync
from core.project_layout.entity.project_layout import DataFileKind
from core.project_layout.project_layout_file import load_layout
from core.settings.display_plan_files import project_file_path
from core.settings.toml_file import read_toml, write_toml_values
from res.constants import DISPLAY_SECTION, TIME_SERIES_PLAN_KEY

# A pane's source as saved: {"kind": "function" or "file", "name": the function
# or the kind of file, its settings, "columns": [...]}; {} for a pane with none
PlanEntry = dict[str, Any]


class LoadTimeSeriesPlan(UseCaseSync[list[PlanEntry] | None]):
    """The source of each time-series pane saved with a project's window layout.
    A project that has saved none, but has a kind of time-series file, shows the
    recording's file of the first such kind. None for neither."""

    def __call__(self, project_dir: str) -> list[PlanEntry] | None:
        section = read_toml(project_file_path(project_dir)).get(DISPLAY_SECTION)
        saved = section.get(TIME_SERIES_PLAN_KEY) if isinstance(section, dict) else None
        if isinstance(saved, list):
            return [entry if isinstance(entry, dict) else {} for entry in saved]

        layout = load_layout(project_dir)
        kinds = [
            role.name
            for role in (layout.data_files if layout else ())
            if role.kind is DataFileKind.TIME_SERIES
        ]
        return [{"kind": "file", "name": kinds[0]}] if kinds else None


class SaveTimeSeriesPlan(UseCaseSync[None]):
    """Saves the source of each time-series pane with a project's window layout,
    keeping the rest of its file"""

    def __call__(self, plan: list[PlanEntry], project_dir: str) -> None:
        write_toml_values(
            project_file_path(project_dir),
            DISPLAY_SECTION,
            {TIME_SERIES_PLAN_KEY: plan or None},
        )

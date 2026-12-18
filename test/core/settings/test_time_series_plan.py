from pathlib import Path

from core.project_layout.entity.project_layout import (
    DataFileKind,
    DataFileRole,
    ProjectLayout,
)
from core.project_layout.project_layout_file import save_layout
from core.settings.save_display_plan import SaveDisplayPlan
from core.settings.time_series_plan import LoadTimeSeriesPlan, SaveTimeSeriesPlan

PLAN = [{"kind": "function", "name": "get_f0", "step": 0.01, "columns": ["f0"]}, {}]


def test_a_saved_plan_loads_again_beside_the_display_plan(tmp_path: Path):
    SaveDisplayPlan()(["waveform", "time_series", "time_series"], str(tmp_path))

    SaveTimeSeriesPlan()(PLAN, str(tmp_path))

    assert LoadTimeSeriesPlan()(str(tmp_path)) == PLAN


def test_with_none_saved_the_first_kind_of_time_series_file_is_shown(tmp_path: Path):
    save_layout(
        str(tmp_path),
        ProjectLayout(
            data_files=(
                DataFileRole("phones", "_phn", ".txt", DataFileKind.ANNOTATION),
                DataFileRole("pitch", "_f0", ".txt", DataFileKind.TIME_SERIES),
                DataFileRole("formants", "_fmt", ".csv", DataFileKind.TIME_SERIES),
            )
        ),
    )

    assert LoadTimeSeriesPlan()(str(tmp_path)) == [{"kind": "file", "name": "pitch"}]


def test_a_project_with_neither_has_no_plan(tmp_path: Path):
    assert LoadTimeSeriesPlan()(str(tmp_path)) is None

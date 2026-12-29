from pathlib import Path

from core.annotation.repository.annotation_repository import AnnotationRepository
from core.base.use_case_sync import UseCaseSync
from core.project_layout.entity.project_layout import DataFileKind
from core.project_layout.project_layout_file import load_layout
from core.time_series.entity.time_series_file import TimeSeriesFile


class ListTimeSeriesFiles(UseCaseSync[list[TimeSeriesFile]]):
    """The files of time-series data that go with the recording `file_stem` of the
    project in `project_dir`, in the order of their kinds in the project's layout"""

    def __init__(self, annotation_repository: AnnotationRepository):
        self.annotation_repository = annotation_repository

    def __call__(self, project_dir: str, file_stem: str) -> list[TimeSeriesFile]:
        layout = load_layout(project_dir)
        recording = next(
            (
                r
                for r in self.annotation_repository.list_recordings()
                if r.file_stem == file_stem
            ),
            None,
        )
        if layout is None or recording is None:
            return []
        return [
            TimeSeriesFile(
                role.name,
                str(Path(project_dir, recording.data_files[role.name])),
                role.series,
            )
            for role in layout.data_files
            if role.kind is DataFileKind.TIME_SERIES
            and role.name in recording.data_files
        ]

from pathlib import Path

from support.annotation_repository import SeedableAnnotationRepository

from core.project.entity.recording import Recording
from core.project_layout.entity.project_layout import (
    DataFileKind,
    DataFileRole,
    ProjectLayout,
)
from core.project_layout.project_layout_file import save_layout
from core.time_series.entity.series_format import SeriesFormat
from core.time_series.entity.time_series_file import TimeSeriesFile
from core.time_series.list_time_series_files import ListTimeSeriesFiles

PITCH = SeriesFormat(" ", 0, ("t", "f0"), 0)


def project(root: Path) -> SeedableAnnotationRepository:
    save_layout(
        str(root),
        ProjectLayout(
            data_files=(
                DataFileRole(
                    "pitch", "_f0", ".txt", DataFileKind.TIME_SERIES, series=PITCH
                ),
                DataFileRole("phones", "_phn", ".txt", DataFileKind.ANNOTATION),
                DataFileRole("formants", "_fmt", ".csv", DataFileKind.TIME_SERIES),
            )
        ),
    )
    repository = SeedableAnnotationRepository()
    repository.upsert_recordings(
        [
            Recording(
                "a/s1",
                "a/s1.wav",
                data_files={"pitch": "a/s1_f0.txt", "formants": "a/s1_fmt.csv"},
            ),
            Recording("a/s2", "a/s2.wav", data_files={"pitch": "a/s2_f0.txt"}),
        ]
    )
    return repository


def test_a_recordings_time_series_files_come_with_how_they_are_read(tmp_path: Path):
    files = ListTimeSeriesFiles(project(tmp_path))(str(tmp_path), "a/s1")

    assert files == [
        TimeSeriesFile("pitch", str(tmp_path / "a/s1_f0.txt"), PITCH),
        TimeSeriesFile("formants", str(tmp_path / "a/s1_fmt.csv"), None),
    ]


def test_only_the_kinds_a_recording_has_are_listed(tmp_path: Path):
    files = ListTimeSeriesFiles(project(tmp_path))(str(tmp_path), "a/s2")

    assert [file.kind for file in files] == ["pitch"]


def test_a_recording_not_in_the_project_has_none(tmp_path: Path):
    assert ListTimeSeriesFiles(project(tmp_path))(str(tmp_path), "nonesuch") == []

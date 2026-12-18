from pathlib import Path

import pytest

from core.project_layout.entity.project_layout import (
    ChannelRole,
    DataFileKind,
    DataFileRole,
    FolderLevel,
    ProjectLayout,
)
from core.project_layout.project_layout_file import (
    layout_from_dict,
    layout_to_dict,
    load_layout,
    save_layout,
)
from core.read_tiers.table_format import ColumnRole, TableFormat, TimeUnit
from core.time_series.entity.series_format import SeriesFormat

FULL_LAYOUT = ProjectLayout(
    annotation_ext=".words",
    annotation_dir="labels",
    include_unpaired_audio=False,
    levels=(FolderLevel(1, "dialect"), FolderLevel(2, "group", "{session}-{age}")),
    filename_template="{talker:3}{n:d}",
    talker_template="{dialect}_{session}_{talker}",
    data_files=(
        DataFileRole(
            "pitch",
            "_f0",
            ".txt",
            DataFileKind.TIME_SERIES,
            series=SeriesFormat(" ", 1, ("time", "f0", "rms"), 0),
        ),
        DataFileRole(
            "phones",
            "_phn",
            ".txt",
            DataFileKind.ANNOTATION,
            "Phone",
            TableFormat(
                "\t",
                2,
                (ColumnRole.END, ColumnRole.START, ColumnRole.LABEL),
                TimeUnit.MILLISECONDS,
            ),
        ),
        DataFileRole("track", "", ".trk"),
    ),
    channels=(ChannelRole("L", "_L", "Ann"), ChannelRole("R", "_R")),
)


def test_layout_survives_a_round_trip_through_a_dict():
    assert layout_from_dict(layout_to_dict(FULL_LAYOUT)) == FULL_LAYOUT


def test_layout_without_annotations_survives_a_round_trip():
    layout = ProjectLayout(annotation_ext=None)

    assert layout_from_dict(layout_to_dict(layout)) == layout


def test_layout_from_a_newer_version_is_rejected():
    with pytest.raises(ValueError):
        layout_from_dict({"version": 99})


def test_layout_with_missing_keys_is_rejected():
    with pytest.raises(ValueError):
        layout_from_dict({"levels": [{"field": "talker"}]})


def test_load_returns_none_without_a_toml_or_section(tmp_path: Path):
    assert load_layout(str(tmp_path)) is None

    (tmp_path / "phonlab.toml").write_text("")

    assert load_layout(str(tmp_path)) is None


def test_load_returns_none_for_a_broken_toml(tmp_path: Path):
    (tmp_path / "phonlab.toml").write_text("this is [not toml")

    assert load_layout(str(tmp_path)) is None


def test_save_then_load_returns_the_same_layout(tmp_path: Path):
    save_layout(str(tmp_path), FULL_LAYOUT)

    assert load_layout(str(tmp_path)) == FULL_LAYOUT


def test_save_keeps_other_settings_in_the_toml(tmp_path: Path):
    (tmp_path / "phonlab.toml").write_text('[other]\nkey = "value"\n')

    save_layout(str(tmp_path), ProjectLayout())

    text = (tmp_path / "phonlab.toml").read_text()
    assert 'key = "value"' in text
    assert "[import]" in text


def test_save_replaces_an_earlier_layout(tmp_path: Path):
    save_layout(str(tmp_path), FULL_LAYOUT)
    save_layout(str(tmp_path), ProjectLayout())

    assert load_layout(str(tmp_path)) == ProjectLayout()


def test_a_time_series_read_plan_is_saved_with_its_role():
    [pitch] = [
        role
        for role in layout_to_dict(FULL_LAYOUT)["data_files"]
        if role["name"] == "pitch"
    ]

    assert pitch["series"] == {
        "delimiter": " ",
        "skip": 1,
        "names": ["time", "f0", "rms"],
        "time_column": 0,
    }

from pathlib import Path

from support.project_tree import talker_tree

from core.project_layout.entity.project_layout import FolderLevel, ProjectLayout
from core.project_layout.infer_layout import InferLayout, infer_layout
from core.project_layout.project_layout_file import (
    LoadProjectLayout,
    SaveProjectLayout,
    load_layout,
    save_layout,
)
from core.project_layout.resolve_recordings import ResolveRecordings, resolve_recordings
from core.project_layout.scan_project_tree import ScanProjectTree, scan_project_tree

# What the functions behind these use cases do is tested next to this file


def test_the_use_cases_give_what_the_functions_give(tmp_path: Path):
    talker_tree(tmp_path, annotated=2)

    scan = ScanProjectTree()(str(tmp_path))
    assert scan == scan_project_tree(str(tmp_path))

    suggestion = InferLayout()(scan)
    assert suggestion == infer_layout(scan)

    layout = suggestion.layout
    assert ResolveRecordings()(scan, layout) == resolve_recordings(scan, layout)


def test_a_layout_is_saved_and_loaded_through_the_use_cases(tmp_path: Path):
    layout = ProjectLayout(levels=(FolderLevel(1, "talker"),))

    SaveProjectLayout()(str(tmp_path), layout)

    assert LoadProjectLayout()(str(tmp_path)) == layout
    assert load_layout(str(tmp_path)) == layout
    save_layout(str(tmp_path), ProjectLayout())
    assert LoadProjectLayout()(str(tmp_path)) == ProjectLayout()

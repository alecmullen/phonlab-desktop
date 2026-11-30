"""Read and write the project database (`phonlab.db`) that phonlab_desktop makes, and
read the annotation files that go into it, from a script or a notebook.

The package is meant to move into the phonlab library, so it must not import anything of
the desktop app (see test/phonlab_project/test_standing_alone.py).

Reading an annotation file
    `read_annotation`, `read_tiers`

Errors
    `ProjectError`
"""

from phonlab_project.errors import ProjectError
from phonlab_project.readers.read_annotation import read_annotation
from phonlab_project.readers.read_tiers import read_tiers

__all__ = ["ProjectError", "read_annotation", "read_tiers"]

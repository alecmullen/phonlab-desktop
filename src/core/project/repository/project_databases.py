from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol

from core.annotation.repository.annotation_repository import AnnotationRepository
from core.read_project.repository.project_reader import ProjectReader


class ProjectDatabases(Protocol):
    """Opens the databases of projects, by folder, for the use cases that a script runs
    on a project the app may not have open"""

    def open_reader(self, folder: Path) -> ProjectReader:
        """The database of the project in `folder`, opened read only, so that it can
        be read while the app has the project open. Raises ProjectError if it is not
        a project database, it is in use, or it was made by a newer version of phonlab
        whose schema this one does not know"""
        ...

    def writing(
        self, folder: Path, create: bool = False
    ) -> AbstractContextManager[AnnotationRepository]:
        """The database of the project in `folder`, to write to while the block runs;
        made if it is missing and `create`. Raises ProjectError if there is none (and
        not `create`), as `open_reader` does, or if another program is writing to it
        and does not finish soon"""
        ...

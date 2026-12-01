from pathlib import Path
from typing import Protocol

from core.read_project.repository.project_reader import ProjectReader


class ProjectDatabases(Protocol):
    """Opens the databases of projects, by folder"""

    def open_reader(self, folder: Path) -> ProjectReader:
        """The database of the project in `folder`, opened read only, so that it can
        be read while the app has the project open. Raises ProjectError if it is not
        a project database, it is in use, or it was made by a newer version of phonlab
        whose schema this one does not know"""
        ...

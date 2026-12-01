"""Read a project database from a script or a notebook, without the desktop app:

    from bootstrap.project_scripting import open_project

    with open_project("my_corpus") as project:
        words = project.words(count="phone")   # a pandas DataFrame

The work is done by the use cases of core; this only gives them the data layer's
databases, as the app's factories do. It imports nothing of Qt."""

from core.read_project.open_project import OpenProject, Project
from data.project.project_databases import SQLiteProjectDatabases

__all__ = ["Project", "open_project"]

project_databases = SQLiteProjectDatabases()

open_project = OpenProject(project_databases)

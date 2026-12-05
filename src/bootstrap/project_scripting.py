"""Make, update and read a project database from a script or a notebook, without the
desktop app:

    from bootstrap.project_scripting import import_project, open_project

    import_project("my_corpus")   # makes phonlab.db (and phonlab.toml)
    with open_project("my_corpus") as project:
        words = project.words(count="phone")   # a pandas DataFrame

The work is done by the use cases of core; this only gives them the data layer's
databases, as the app's factories do. It imports nothing of Qt."""

from core.import_metadata.entity.table_import_result import TableImportResult
from core.import_metadata.import_talker_table import ImportTalkerTable
from core.import_words.import_word_table import ImportWordTable
from core.project.entity.project_error import ProjectError
from core.project.import_project import (
    AddRecordings,
    ImportNeedsReview,
    ImportProject,
    ImportResult,
    UpdateAnnotations,
    describe_project,
)
from core.read_project.open_project import OpenProject, Project
from data.project.project_databases import SQLiteProjectDatabases

__all__ = [
    "ImportNeedsReview",
    "ImportResult",
    "Project",
    "ProjectError",
    "TableImportResult",
    "add_recordings",
    "describe_project",
    "import_project",
    "import_talkers",
    "import_words",
    "open_project",
    "update_annotations",
]

project_databases = SQLiteProjectDatabases()

open_project = OpenProject(project_databases)
import_project = ImportProject(project_databases)
add_recordings = AddRecordings(project_databases)
update_annotations = UpdateAnnotations(project_databases)
import_talkers = ImportTalkerTable(project_databases)
import_words = ImportWordTable(project_databases)

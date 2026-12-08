from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy.exc import DatabaseError, OperationalError

from core.project.constants import PROJECT_DATABASE_FILENAME
from core.project.entity.project_error import ProjectError
from core.project.repository.project_databases import ProjectDatabases
from data.annotation.datasource.annotation_datasource import AnnotationDataSource
from data.annotation.repository.annotation_repository import DataAnnotationRepository
from data.base.database import SQLiteDatabase
from data.base.schema_info import SCHEMA_VERSION
from data.project.datasource.project_datasource import ProjectDataSource
from data.project.repository.project_reader import DataProjectReader


def in_use(file: Path) -> ProjectError:
    return ProjectError(
        f"{file} is in use by another program (the desktop app may have the project "
        "open); close it or try again"
    )


class SQLiteProjectDatabases(ProjectDatabases):
    """The SQLite databases (phonlab.db) of projects"""

    def open_reader(self, folder: Path) -> DataProjectReader:
        file = folder / PROJECT_DATABASE_FILENAME
        database = SQLiteDatabase()
        database.connect(str(folder), read_only=True)
        reader = DataProjectReader(ProjectDataSource(database))
        try:
            check_project_database(reader, file)
        except DatabaseError as error:
            reader.close()
            if "locked" in str(error):
                raise in_use(file) from error
            raise ProjectError(
                f"{file} is not a project database: {error.orig}"
            ) from error
        except ProjectError:
            reader.close()
            raise
        return reader

    @contextmanager
    def writing(
        self, folder: Path, create: bool = False
    ) -> Iterator[DataAnnotationRepository]:
        file = folder / PROJECT_DATABASE_FILENAME
        if file.is_file():
            self.open_reader(folder).close()  # refuses what it cannot read
        elif not create:
            raise ProjectError(f"There is no project database at {file}")
        database = SQLiteDatabase()
        try:
            database.connect(str(folder))
            yield DataAnnotationRepository(AnnotationDataSource(database))
        except OperationalError as error:
            if "locked" in str(error):
                raise in_use(file) from error
            raise
        finally:
            database.close()


def check_project_database(reader: DataProjectReader, file: Path) -> None:
    """Raises ProjectError if the database is not a project's, or its schema is newer
    than the one the entities define"""
    tables = reader.list_tables()
    if "recording" not in tables or "annotation_label" not in tables:
        raise ProjectError(f"{file} is not a project database: it has no recordings")
    version = reader.schema_version()
    if version > SCHEMA_VERSION:
        raise ProjectError(
            f"{file} has schema version {version}, which is newer than the "
            f"{SCHEMA_VERSION} this version of phonlab knows; update phonlab"
        )

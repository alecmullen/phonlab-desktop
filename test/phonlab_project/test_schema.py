import sqlite3
from pathlib import Path

import pytest

from phonlab_project import schema
from phonlab_project.errors import ProjectError


def table_names(connection: sqlite3.Connection) -> set[str]:
    rows = connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    return {name for (name,) in rows}


def test_create_tables_makes_the_core_tables_and_marks_the_version():
    connection = sqlite3.connect(":memory:")

    schema.create_tables(connection)

    assert {"recording", "talker", "annotation_label", "recording_talker"} <= (
        table_names(connection)
    )
    assert schema.schema_version(connection) == schema.SCHEMA_VERSION


def test_create_tables_leaves_a_version_that_is_already_there():
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA user_version = 1")

    schema.create_tables(connection)
    schema.create_tables(connection)  # making them again changes nothing

    assert schema.schema_version(connection) == 1


def test_a_database_without_a_version_is_the_first_version(tmp_path: Path):
    connection = sqlite3.connect(":memory:")

    assert schema.check_version(connection, tmp_path / "phonlab.db") == 1


def test_a_database_from_a_newer_phonlab_is_refused(tmp_path: Path):
    connection = sqlite3.connect(":memory:")
    connection.execute(f"PRAGMA user_version = {schema.SCHEMA_VERSION + 1}")

    with pytest.raises(ProjectError, match="newer"):
        schema.check_version(connection, tmp_path / "phonlab.db")


def test_add_column_ignores_case_and_adds_it_once():
    connection = sqlite3.connect(":memory:")
    schema.create_tables(connection)

    schema.add_column(connection, "talker", "Age", "INTEGER")
    schema.add_column(connection, "talker", "age", "INTEGER")

    assert schema.table_columns(connection, "talker") == {"id", "name", "Age"}


def test_writing_needs_a_database_unless_asked_to_make_one(tmp_path: Path):
    with (
        pytest.raises(ProjectError, match="no project database"),
        schema.writing(tmp_path),
    ):
        pass

    with schema.writing(tmp_path, create=True) as connection:
        connection.execute("INSERT INTO talker (name) VALUES ('a')")

    assert (tmp_path / schema.DATABASE_FILENAME).is_file()
    with schema.writing(tmp_path) as connection:
        assert connection.execute("SELECT name FROM talker").fetchall() == [("a",)]


def test_writing_rolls_back_when_the_block_raises(tmp_path: Path):
    with schema.writing(tmp_path, create=True):
        pass

    with pytest.raises(RuntimeError), schema.writing(tmp_path) as connection:
        connection.execute("INSERT INTO talker (name) VALUES ('a')")
        raise RuntimeError

    with schema.writing(tmp_path) as connection:
        assert connection.execute("SELECT name FROM talker").fetchall() == []


def test_writing_refuses_a_file_that_is_not_a_database(tmp_path: Path):
    (tmp_path / schema.DATABASE_FILENAME).write_text("not a database" * 100)

    with (
        pytest.raises(ProjectError, match="not a project database"),
        schema.writing(tmp_path),
    ):
        pass


def test_writing_says_so_when_another_program_has_the_database_locked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(schema, "LOCK_TIMEOUT", 0.05)
    with schema.writing(tmp_path, create=True):
        pass
    other = sqlite3.connect(tmp_path / schema.DATABASE_FILENAME)
    other.execute("BEGIN EXCLUSIVE")
    try:
        with (
            pytest.raises(ProjectError, match="in use by another program"),
            schema.writing(tmp_path),
        ):
            pass
    finally:
        other.rollback()
        other.close()

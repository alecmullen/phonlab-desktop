from pathlib import Path

from sqlalchemy import (
    Column,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    delete,
    inspect,
    select,
    update,
)

import data.annotation.datasource.annotation_datasource  # noqa: F401 - the tables
from data.annotation.datasource.annotation_datasource import AnnotationDataSource
from data.annotation.repository.annotation_repository import DataAnnotationRepository
from data.base.database import SQLiteDatabase
from data.base.schema_info import SCHEMA_VERSION, SchemaInfoEntity


def connected(directory: Path) -> SQLiteDatabase:
    database = SQLiteDatabase()
    database.connect(str(directory))
    return database


def set_version(database: SQLiteDatabase, version: int | None) -> None:
    with database.engine.begin() as connection:
        if version is None:
            connection.execute(delete(SchemaInfoEntity))
        else:
            connection.execute(update(SchemaInfoEntity).values(version=version))


def test_a_new_database_is_marked_with_the_schema_version(tmp_path: Path):
    database = connected(tmp_path)

    assert database.schema_version() == SCHEMA_VERSION
    database.close()


def test_a_database_made_before_versions_were_kept_is_marked_when_opened(
    tmp_path: Path,
):
    database = connected(tmp_path)
    set_version(database, None)
    database.close()

    database = connected(tmp_path)

    with database.engine.connect() as connection:
        versions = list(connection.scalars(select(SchemaInfoEntity.version)))
    assert versions == [SCHEMA_VERSION]
    database.close()


def test_a_version_the_database_already_has_is_left_alone(tmp_path: Path):
    database = connected(tmp_path)
    set_version(database, SCHEMA_VERSION + 1)
    database.close()

    database = connected(tmp_path)

    assert database.schema_version() == SCHEMA_VERSION + 1
    database.close()


def test_a_reset_database_is_marked_too(tmp_path: Path):
    database = connected(tmp_path)
    database.reset()

    assert database.schema_version() == SCHEMA_VERSION
    database.close()


def test_the_version_is_not_one_of_the_tables_of_the_project(tmp_path: Path):
    database = connected(tmp_path)

    tables = DataAnnotationRepository(AnnotationDataSource(database)).list_tables()

    assert SchemaInfoEntity.__tablename__ not in tables
    database.close()


def test_a_database_made_before_recordings_were_kept_is_brought_up_to_date(
    tmp_path: Path,
):
    """The tables of a project made when the database only kept annotations"""
    old = MetaData()
    annotation = Table(
        "annotation",
        old,
        Column("id", Integer, primary_key=True),
        Column("file_stem", String(255), unique=True),
    )
    node = Table(
        "annotation_node",
        old,
        Column("id", Integer, primary_key=True),
        Column("annotation_id", ForeignKey("annotation.id")),
        Column("time", Float),
    )
    tier = Table(
        "annotation_type",
        old,
        Column("id", Integer, primary_key=True),
        Column("annotation_id", ForeignKey("annotation.id")),
        Column("name", String(255)),
    )
    label = Table(
        "annotation_label",
        old,
        Column("id", Integer, primary_key=True),
        Column("annotation_type_id", ForeignKey("annotation_type.id")),
        Column("label_text", Text),
        Column("start_node_id", ForeignKey("annotation_node.id")),
        Column("end_node_id", ForeignKey("annotation_node.id")),
    )
    engine = create_engine(f"sqlite:///{tmp_path / 'phonlab.db'}")
    with engine.begin() as connection:
        old.create_all(connection)
        connection.execute(annotation.insert().values(file_stem="a"))
        connection.execute(
            node.insert(), [{"annotation_id": 1, "time": t} for t in (0.0, 1.0)]
        )
        connection.execute(tier.insert().values(annotation_id=1, name="word"))
        connection.execute(
            label.insert().values(
                annotation_type_id=1, label_text="hello", start_node_id=1, end_node_id=2
            )
        )
    engine.dispose()

    database = connected(tmp_path)
    repository = DataAnnotationRepository(AnnotationDataSource(database))

    names = inspect(database.engine).get_table_names()
    assert "annotation" not in names and "recording" in names
    annotation = repository.find_annotation_by_file_stem("a")
    assert annotation is not None
    assert [label.label for label in annotation.types[0].labels] == ["hello"]
    assert [r.file_stem for r in repository.list_recordings()] == ["a"]
    assert database.schema_version() == SCHEMA_VERSION
    database.close()

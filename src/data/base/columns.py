"""Columns that are added to a table while the app runs: those of information a
researcher adds to talkers, recordings or words from a table of their own, and those
an older database lacks. Everything goes through SQLAlchemy, which writes the SQL of
the database in use; nothing here is particular to SQLite."""

from sqlalchemy import (
    Column,
    Connection,
    Float,
    Integer,
    MetaData,
    Table,
    Text,
    inspect,
)
from sqlalchemy.types import TypeEngine

from core.import_metadata.entity.metadata import SqlType

# the column type of each kind of information a researcher adds
COLUMN_TYPES: dict[SqlType, type[TypeEngine]] = {
    SqlType.INTEGER: Integer,
    SqlType.REAL: Float,
    SqlType.TEXT: Text,
}


def column_names(connection: Connection, table: str) -> list[str]:
    """The names of the columns of a table as the database has it, in order"""
    return [column["name"] for column in inspect(connection).get_columns(table)]


def add_column(connection: Connection, table: str, column: Column) -> None:
    """Add a column to a table that lacks it. The column may not be a primary key
    and must allow empty values, as the rows the table has get none"""
    preparer = connection.dialect.identifier_preparer
    sql_type = column.type.compile(dialect=connection.dialect)
    references = ""
    for foreign_key in column.foreign_keys:
        target = foreign_key.column
        references = (
            f" REFERENCES {preparer.quote(target.table.name)} "
            f"({preparer.quote(target.name)})"
        )
    connection.exec_driver_sql(
        f"ALTER TABLE {preparer.quote(table)} "
        f"ADD COLUMN {preparer.quote(column.name)} {sql_type}{references}"
    )


def add_columns_if_missing(
    connection: Connection, table: str, columns: list[Column]
) -> None:
    """Add the columns a table lacks, ignoring case as the database does"""
    present = {name.casefold() for name in column_names(connection, table)}
    for column in columns:
        if column.name.casefold() not in present:
            add_column(connection, table, column)


def reflect(connection: Connection, table: str) -> Table:
    """The table as the database has it, with the columns added to it"""
    return Table(table, MetaData(), autoload_with=connection)

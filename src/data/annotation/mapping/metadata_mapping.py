# what added information is about -> (table entity, column that identifies a row)
import re

from sqlalchemy import Column, Float, Integer, Text
from sqlalchemy.types import TypeEngine

from core.import_metadata.entity.metadata import MetadataColumn, MetadataTarget, SqlType
from core.inspect_database.entity.table_data import TableData
from data.annotation.entity.recording import RecordingEntity
from data.annotation.entity.talker import TalkerEntity
from data.base.base_entity import BaseEntity
from data.base.table_info import TableInfo

# the column type of each kind of information a researcher adds
COLUMN_TYPES: dict[SqlType, type[TypeEngine]] = {
    SqlType.INTEGER: Integer,
    SqlType.REAL: Float,
    SqlType.TEXT: Text,
}

METADATA_TABLES: dict[MetadataTarget, tuple[type[BaseEntity], str]] = {
    MetadataTarget.RECORDING: (RecordingEntity, "file_stem"),
    MetadataTarget.TALKER: (TalkerEntity, "name"),
}

SAFE_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def metadata_table(target: MetadataTarget) -> tuple[type[BaseEntity], str]:
    return METADATA_TABLES[target]


def to_sql_columns(columns: list[MetadataColumn]) -> list[Column]:
    for column in columns:
        if not SAFE_NAME.fullmatch(column.name):
            raise ValueError(f"Not a usable column name: {column.name!r}")
    return [
        Column(column.name, COLUMN_TYPES[column.sql_type](), nullable=True)
        for column in columns
    ]


def to_table_data(table: TableInfo) -> TableData:
    return TableData(
        name=table.name, columns=table.columns, rows=table.rows, n_rows=table.n_rows
    )

from sqlalchemy import Select, func, inspect, select
from sqlalchemy.orm import aliased

from core.read_project.entity.project_table import TableColumn, TableRows
from data.annotation.entity.annotation import AnnotationEntity
from data.annotation.entity.annotation_label import AnnotationLabelEntity
from data.annotation.entity.annotation_node import AnnotationNodeEntity
from data.annotation.entity.annotation_type import AnnotationTypeEntity
from data.annotation.entity.recording_talker import RecordingTalkerEntity
from data.annotation.entity.talker import TalkerEntity
from data.base.base_entity import BaseEntity
from data.base.columns import reflect
from data.base.database import stored_version
from data.base.datasource import DataSource
from data.base.schema_info import SCHEMA_VERSION, SchemaInfoEntity

HIDDEN_TABLES = (SchemaInfoEntity.__tablename__,)


class ProjectDataSource(DataSource):
    """Reads the project database for analysis, with SQLAlchemy; changes nothing"""

    def schema_version(self) -> int:
        with self.database.engine.connect() as connection:
            return stored_version(connection) or SCHEMA_VERSION

    def list_tables(self) -> list[str]:
        with self.database.engine.connect() as connection:
            return sorted(
                name
                for name in inspect(connection).get_table_names()
                if name not in HIDDEN_TABLES
            )

    def _check_table(self, table: str):
        tables = self.list_tables()
        if table not in tables:
            raise ValueError(
                f"The project has no table called {table!r}; it has {tables}"
            )

    def table_columns(self, table: str) -> list[TableColumn]:
        self._check_table(table)
        entity_table = BaseEntity.metadata.tables.get(table)
        core = set() if entity_table is None else set(entity_table.columns.keys())
        with self.database.engine.connect() as connection:
            return [
                TableColumn(
                    column["name"],
                    str(column["type"]),
                    "core" if column["name"] in core else "added",
                )
                for column in inspect(connection).get_columns(table)
            ]

    def read_rows(self, table: str) -> TableRows:
        self._check_table(table)
        with self.database.engine.connect() as connection:
            reflected = reflect(connection, table)
            statement = select(reflected)
            if "id" in reflected.c:
                statement = statement.order_by(reflected.c.id)
            rows = connection.execute(statement)
            return TableRows(list(rows.keys()), [tuple(row) for row in rows])

    def recording_talkers(self) -> TableRows:
        return self._rows(
            select(
                AnnotationEntity.file_stem.label("recording"),
                TalkerEntity.name.label("talker"),
            )
            .select_from(RecordingTalkerEntity)
            .join(
                AnnotationEntity,
                AnnotationEntity.id == RecordingTalkerEntity.recording_id,
            )
            .join(TalkerEntity, TalkerEntity.id == RecordingTalkerEntity.talker_id)
            .order_by(RecordingTalkerEntity.id)
        )

    def tiers(self) -> TableRows:
        return self._rows(
            select(
                AnnotationEntity.file_stem.label("recording"),
                AnnotationTypeEntity.name.label("tier"),
                TalkerEntity.name.label("talker"),
                func.count(AnnotationLabelEntity.id).label("n_labels"),
            )
            .select_from(AnnotationTypeEntity)
            .join(
                AnnotationEntity,
                AnnotationEntity.id == AnnotationTypeEntity.annotation_id,
            )
            .outerjoin(TalkerEntity, TalkerEntity.id == AnnotationTypeEntity.talker_id)
            .outerjoin(
                AnnotationLabelEntity,
                AnnotationLabelEntity.annotation_type_id == AnnotationTypeEntity.id,
            )
            .group_by(
                AnnotationTypeEntity.id,
                AnnotationEntity.id,
                AnnotationEntity.file_stem,
                AnnotationTypeEntity.name,
                TalkerEntity.name,
            )
            .order_by(AnnotationEntity.id, AnnotationTypeEntity.id)
        )

    def labels(
        self,
        tiers: list[str] | None = None,
        recordings: list[str] | None = None,
        talkers: list[str] | None = None,
    ) -> TableRows:
        start = aliased(AnnotationNodeEntity)
        end = aliased(AnnotationNodeEntity)
        statement = (
            select(
                AnnotationEntity.file_stem.label("recording"),
                AnnotationTypeEntity.name.label("tier"),
                TalkerEntity.name.label("talker"),
                start.time.label("t1"),
                end.time.label("t2"),
                AnnotationLabelEntity.label_text.label("label"),
            )
            .select_from(AnnotationLabelEntity)
            .join(
                AnnotationTypeEntity,
                AnnotationTypeEntity.id == AnnotationLabelEntity.annotation_type_id,
            )
            .join(
                AnnotationEntity,
                AnnotationEntity.id == AnnotationTypeEntity.annotation_id,
            )
            .join(start, start.id == AnnotationLabelEntity.start_node_id)
            .join(end, end.id == AnnotationLabelEntity.end_node_id)
            .outerjoin(TalkerEntity, TalkerEntity.id == AnnotationTypeEntity.talker_id)
            .order_by(
                AnnotationEntity.id, AnnotationTypeEntity.id, start.time, end.time
            )
        )
        if tiers is not None:
            statement = statement.where(AnnotationTypeEntity.name.in_(tiers))
        if recordings is not None:
            statement = statement.where(AnnotationEntity.file_stem.in_(recordings))
        if talkers is not None:
            statement = statement.where(TalkerEntity.name.in_(talkers))
        return self._rows(statement)

    def _rows(self, statement: Select) -> TableRows:
        with self.database.engine.connect() as connection:
            rows = connection.execute(statement)
            return TableRows(list(rows.keys()), [tuple(row) for row in rows])

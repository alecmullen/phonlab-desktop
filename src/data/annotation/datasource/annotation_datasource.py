import re
from collections import Counter
from typing import Any

from sqlalchemy import (
    Column,
    Row,
    bindparam,
    delete,
    exists,
    func,
    inspect,
    or_,
    select,
    update,
)
from sqlalchemy.orm import Session, aliased, selectinload

from core.project.entity.recording import RecordingUpsertResult
from data.annotation.entity.annotation_label import AnnotationLabelEntity
from data.annotation.entity.annotation_node import AnnotationNodeEntity
from data.annotation.entity.annotation_type import AnnotationTypeEntity
from data.annotation.entity.recording import RecordingEntity
from data.annotation.entity.recording_channel import RecordingChannelEntity
from data.annotation.entity.recording_talker import RecordingTalkerEntity
from data.annotation.entity.talker import TalkerEntity
from data.annotation.entity.word import WordEntity
from data.annotation.mapping.annotation_mapping import set_recording_columns
from data.base.base_entity import BaseEntity
from data.base.columns import COLUMN_TYPES, add_columns_if_missing, reflect
from data.base.datasource import DataSource
from data.base.schema_info import SchemaInfoEntity

SAFE_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

# what added information is about -> (table entity, column that identifies a row)
METADATA_TABLES: dict[MetadataTarget, tuple[type[BaseEntity], str]] = {
    MetadataTarget.RECORDING: (RecordingEntity, "file_stem"),
    MetadataTarget.TALKER: (TalkerEntity, "name"),
}


# When a table is read to be looked at, a column that points at a row of one of these
# tables shows this column of that row instead of the row's number
READABLE_COLUMN = {
    "recording": "file_stem",
    "talker": "name",
    "annotation_type": "name",
    "annotation_node": "time",
}
NODE_TABLE = "annotation_node"  # its times are shown with three places

FIRST_TABLES = ("recording", "talker", "recording_talker", "recording_channel")
# tables that say something about the database, not about the project
HIDDEN_TABLES = (SchemaInfoEntity.__tablename__,)


def _three_places(value: float | None) -> str | None:
    """A time as text with three places after the decimal point"""
    return None if value is None else f"{value:.3f}"


def _added_columns(columns: list[MetadataColumn]) -> list[Column]:
    for column in columns:
        if not SAFE_NAME.fullmatch(column.name):
            raise ValueError(f"Not a usable column name: {column.name!r}")
    return [
        Column(column.name, COLUMN_TYPES[column.sql_type](), nullable=True)
        for column in columns
    ]


class AnnotationDataSource(DataSource):
    def find_annotation_by_file_stem(self, file_stem: str) -> RecordingEntity | None:
        with self.database.open_session() as session:
            stmt = (
                select(RecordingEntity)
                .where(RecordingEntity.file_stem == file_stem)
                .options(
                    selectinload(RecordingEntity.nodes),
                    selectinload(RecordingEntity.types).selectinload(
                        AnnotationTypeEntity.labels
                    ),
                )
            )
            annotation = session.scalar(stmt)

        return annotation

    def find_labels_by_tier_name(
        self, tier_name: str, file_stem: str | None = None
    ) -> list[Row]:
        """Rows of (file_stem, tier name, label id, label text, start node id,
        end node id, start time, end time) for every label on tiers with this name"""
        start_node = aliased(AnnotationNodeEntity)
        end_node = aliased(AnnotationNodeEntity)
        stmt = (
            select(
                RecordingEntity.file_stem,
                AnnotationTypeEntity.name,
                AnnotationLabelEntity.id,
                AnnotationLabelEntity.label_text,
                AnnotationLabelEntity.start_node_id,
                AnnotationLabelEntity.end_node_id,
                start_node.time,
                end_node.time,
            )
            .join(
                AnnotationTypeEntity,
                AnnotationTypeEntity.annotation_id == RecordingEntity.id,
            )
            .join(
                AnnotationLabelEntity,
                AnnotationLabelEntity.annotation_type_id == AnnotationTypeEntity.id,
            )
            .join(start_node, start_node.id == AnnotationLabelEntity.start_node_id)
            .join(end_node, end_node.id == AnnotationLabelEntity.end_node_id)
            .where(AnnotationTypeEntity.name == tier_name)
        )
        if file_stem is not None:
            stmt = stmt.where(RecordingEntity.file_stem == file_stem)

        with self.database.open_session() as session:
            return list(session.execute(stmt).all())

    def get_annotation_by_id(self, id: int) -> RecordingEntity:
        with self.database.open_session() as session:
            stmt = (
                select(RecordingEntity)
                .where(RecordingEntity.id == id)
                .options(
                    selectinload(RecordingEntity.nodes),
                    selectinload(RecordingEntity.types).selectinload(
                        AnnotationTypeEntity.labels
                    ),
                )
            )
            annotation = session.scalar(stmt)

        if annotation is None:
            raise ValueError("Annotation with that id does not exist in database")

        return annotation

    def add_annotation(self, annotation: RecordingEntity) -> int:
        with self.database.open_session() as session:
            session.add(annotation)
            session.flush()
            id = annotation.id
            session.commit()

        return id

    def add_annotations_if_missing(self, file_stems: list[str]):
        with self.database.open_session() as session:
            existing = set(
                session.scalars(
                    select(RecordingEntity.file_stem).where(
                        RecordingEntity.file_stem.in_(file_stems)
                    )
                )
            )
            session.add_all(
                RecordingEntity(file_stem=stem)
                for stem in dict.fromkeys(file_stems)
                if stem not in existing
            )
            session.commit()

    def reset(self) -> str | None:
        return self.database.reset()

    def close(self):
        self.database.close()

    def clear_annotation(self, annotation_id: int):
        with self.database.open_session() as session:
            annotation = session.get(RecordingEntity, annotation_id)
            if annotation is None:
                raise ValueError("Annotation with that id does not exist in database")
            annotation.types.clear()
            annotation.nodes.clear()
            session.commit()

    def list_tier_names(self) -> list[str]:
        with self.database.open_session() as session:
            stmt = select(AnnotationTypeEntity.name).distinct()
            names = list(session.scalars(stmt))

        return sorted(names, key=lambda name: (name.casefold(), name))

    def find_node_by_time(
        self, annotation_id: int, time: float, threshold: float
    ) -> AnnotationNodeEntity | None:
        with self.database.open_session() as session:
            stmt = (
                select(AnnotationNodeEntity)
                .where(AnnotationNodeEntity.annotation_id == annotation_id)
                .where(
                    AnnotationNodeEntity.time.between(
                        time - threshold, time + threshold
                    )
                )
            )

            node = session.scalar(stmt)

        return node

    def list_nodes(self, annotation_id: int) -> list[AnnotationNodeEntity]:
        """The nodes of an annotation, in time order"""
        with self.database.open_session() as session:
            stmt = (
                select(AnnotationNodeEntity)
                .where(AnnotationNodeEntity.annotation_id == annotation_id)
                .order_by(AnnotationNodeEntity.time)
            )
            return list(session.scalars(stmt))

    def add_node(self, node: AnnotationNodeEntity) -> AnnotationNodeEntity:
        with self.database.open_session() as session:
            session.add(node)
            session.commit()
            session.refresh(node)
        return node

    def add_nodes(
        self, nodes: list[AnnotationNodeEntity]
    ) -> list[AnnotationNodeEntity]:
        with self.database.open_session() as session:
            session.add_all(nodes)
            session.expire_on_commit = False
            session.commit()
        return nodes

    def update_node(self, node: AnnotationNodeEntity):
        with self.database.open_session() as session:
            session.merge(node)
            session.commit()

    def delete_node(self, node_id: int):
        with self.database.open_session() as session:
            stmt = delete(AnnotationNodeEntity).where(
                AnnotationNodeEntity.id == node_id
            )
            session.execute(stmt)
            session.commit()

    def delete_nodes_if_no_labels(self, node_ids: list[int]) -> list[int]:
        with self.database.open_session() as session:
            stmt = (
                delete(AnnotationNodeEntity)
                .where(
                    AnnotationNodeEntity.id.in_(node_ids),
                    ~exists().where(
                        or_(
                            AnnotationLabelEntity.start_node_id
                            == AnnotationNodeEntity.id,
                            AnnotationLabelEntity.end_node_id
                            == AnnotationNodeEntity.id,
                        )
                    ),
                )
                .returning(AnnotationNodeEntity.id)
            )
            result = session.execute(stmt)
            deleted_ids = [row.id for row in result.fetchall()]
            session.commit()

        return deleted_ids

    def add_types(self, types: list[AnnotationTypeEntity]):
        with self.database.open_session() as session:
            session.add_all(types)
            session.commit()

    def set_tier_talkers(self, annotation_id: int, talkers: dict[str, str]):
        """Says who produced each tier of an annotation (tier name -> talker name),
        adding the talker to the table of talkers if it is not there"""
        with self.database.open_session() as session:
            known = {
                talker.name: talker
                for talker in session.scalars(
                    select(TalkerEntity).where(TalkerEntity.name.in_(talkers.values()))
                )
            }
            for name in set(talkers.values()) - known.keys():
                known[name] = TalkerEntity(name=name)
                session.add(known[name])
            for type in session.scalars(
                select(AnnotationTypeEntity).where(
                    AnnotationTypeEntity.annotation_id == annotation_id,
                    AnnotationTypeEntity.name.in_(talkers),
                )
            ):
                type.talker = known[talkers[type.name]]
            session.commit()

    def read_tier_talkers(self, annotation_id: int) -> dict[int, str]:
        """The talker of each tier of an annotation that has one (tier id -> talker
        name)"""
        with self.database.open_session() as session:
            rows = session.execute(
                select(AnnotationTypeEntity.id, TalkerEntity.name)
                .join(TalkerEntity, TalkerEntity.id == AnnotationTypeEntity.talker_id)
                .where(AnnotationTypeEntity.annotation_id == annotation_id)
            )
            return {id: name for id, name in rows}

    def add_label(self, label: AnnotationLabelEntity) -> AnnotationLabelEntity:
        with self.database.open_session() as session:
            session.add(label)
            session.commit()
            session.refresh(label)
        return label

    def merge_label(self, label: AnnotationLabelEntity):
        with self.database.open_session() as session:
            session.merge(label)
            session.commit()

    def delete_label(self, label: AnnotationLabelEntity):
        with self.database.open_session() as session:
            label = session.merge(label)
            session.delete(label)
            session.commit()

    def list_recordings(self) -> list[RecordingEntity]:
        with self.database.open_session() as session:
            stmt = (
                select(RecordingEntity)
                .order_by(RecordingEntity.file_stem)
                .options(
                    selectinload(RecordingEntity.talker_links).selectinload(
                        RecordingTalkerEntity.talker
                    ),
                )
            )
            return list(session.scalars(stmt))

    def list_channels(self) -> dict[int, list[RecordingChannelEntity]]:
        """The channel rows of each recording that has some (by recording id). A
        project without recordings stored as one file per channel has no such table"""
        if not self._has_channel_table():
            return {}
        with self.database.open_session() as session:
            rows = session.scalars(
                select(RecordingChannelEntity)
                .order_by(RecordingChannelEntity.id)
                .options(selectinload(RecordingChannelEntity.talker))
            )
            by_recording: dict[int, list[RecordingChannelEntity]] = {}
            for row in rows:
                by_recording.setdefault(row.recording_id, []).append(row)
            return by_recording

    def _has_channel_table(self) -> bool:
        return inspect(self.database.engine).has_table(
            RecordingChannelEntity.__tablename__
        )

    def _upsert_talkers(self, session: Session, talkers: set[TalkerEntity]) -> set[TalkerEntity]:
        names = [talker.name for talker in talkers]
        existing = {
            talker.name: talker
            for talker in session.scalars(
                select(TalkerEntity).where(TalkerEntity.name.in_(names))
            )
        }

        new_talkers = {talker for talker in talkers if talker.name not in existing}
        session.add_all(new_talkers)

        return new_talkers | set(existing.values())

    def upsert_channels(self, session: Session, channels: list[RecordingChannelEntity]):
        if self._channels_content(channels) == self._channels_content(
            entity.channel_files
        ):
            return

        if entity.id is None:
            session.flush()  # a recording that is new has no id yet
        session.execute(
            delete(RecordingChannelEntity).where(
                RecordingChannelEntity.recording_id == entity.id
            )
        )
        session.add_all(channel_entities)

    def upsert_recordings(
        self, recordings: list[RecordingEntity], remove_others: bool = True
    ) -> RecordingUpsertResult:
        """Creates or updates the annotation row of every recording in one
        transaction. With remove_others, rows of other recordings that hold no
        annotation content (no nodes and no tiers) are removed"""
        created = updated = removed = 0
        if any(recording.channel_files for recording in recordings):
            BaseEntity.metadata.tables[RecordingChannelEntity.__tablename__].create(
                self.database.engine, checkfirst=True
            )
        channels = self.list_channels()
        with self.database.open_session() as session:
            existing = {
                entity.file_stem: entity
                for entity in session.scalars(
                    select(RecordingEntity).options(
                        selectinload(RecordingEntity.talkers).selectinload(
                            RecordingTalkerEntity.talker
                        )
                    )
                )
            }
            wanted = {recording.file_stem for recording in recordings}

            talkers = {
                talker.name: talker for talker in session.scalars(select(TalkerEntity))
            }

            for talker in {
                talker.talker
                for r in recordings
                for talker in r.talkers
                if talker.talker.name not in talkers
            }:
                talkers[talker.name] = talker
                session.add(talkers[talker.name])

            for recording in recordings:
                entity = existing.get(recording.file_stem)
                if entity is None:
                    entity = RecordingEntity(file_stem=recording.file_stem)
                    session.add(entity)
                    created += 1
                else:
                    updated += 1
                set_recording_columns(entity, recording)

                linked_talkers = [
                    talkers[link.talker.name] for link in recording.talkers
                ]
                self._set_talker_links(session, entity, linked_talkers)
                channels = [channels[entity.id]]
                self._set_channels(session, entity, channels)

            for file_stem, entity in existing.items():
                if not remove_others or file_stem in wanted:
                    continue
                has_content = session.scalar(
                    select(
                        exists().where(AnnotationTypeEntity.annotation_id == entity.id)
                        | exists().where(
                            AnnotationNodeEntity.annotation_id == entity.id
                        )
                    )
                )
                if not has_content:
                    if entity.id in channels:
                        session.execute(
                            delete(RecordingChannelEntity).where(
                                RecordingChannelEntity.recording_id == entity.id
                            )
                        )
                    session.delete(entity)
                    removed += 1

            session.commit()
        return RecordingUpsertResult(created, updated, removed)

    def _set_talker_links(
        self,
        session: Session,
        entity: RecordingEntity,
        talkers: list[TalkerEntity],
    ):
        """Make the talkers linked to a recording the ones it has. Links that are
        already right are left alone; otherwise the old ones are deleted before the
        new ones are added, as a link may come back unchanged"""
        names = {talker.name for talker in talkers}

        if {link.talker.name for link in entity.talkers} != names:
            if entity.talkers:
                entity.talkers.clear()
                session.flush()
            entity.talkers = [
                RecordingTalkerEntity(talker=talker) for talker in talkers
            ]

    def _channels_content(
        self, channel_entities: list[RecordingChannelEntity]
    ) -> list[tuple[str, str, str]]:
        """Get list decribing content of list of channel entities comparison for comparison"""
        return sorted(
            (
                channel_entity.channel,
                channel_entity.audio_file,
                channel_entity.talker.name
                if channel_entity.talker is not None
                else None,
            )
            for channel_entity in channel_entities
        )

    def _set_channels(
        self,
        session: Session,
        entity: RecordingEntity,
        channel_entities: list[RecordingChannelEntity],
    ):
        """Make the channel rows of a recording the ones it has (`existing` is what
        the database had when the update began). Rows that are already right are left
        alone."""
        if self._channels_content(channel_entities) == self._channels_content(
            entity.channel_files
        ):
            return

        if entity.id is None:
            session.flush()  # a recording that is new has no id yet
        session.execute(
            delete(RecordingChannelEntity).where(
                RecordingChannelEntity.recording_id == entity.id
            )
        )
        session.add_all(channel_entities)

    def list_talkers(self) -> list[str]:
        with self.database.open_session() as session:
            return list(
                session.scalars(select(TalkerEntity.name).order_by(TalkerEntity.name))
            )

    def builtin_columns(self, target: MetadataTarget) -> list[str]:
        entity, _ = METADATA_TABLES[target]
        return [column.name for column in entity.__table__.columns]

    def add_metadata(
        self,
        target: MetadataTarget,
        columns: list[MetadataColumn],
        values: dict[str, dict[str, Any]],
    ) -> int:
        """Adds the columns to the table of `target` if it lacks them, then sets
        their values on the rows named in `values` (key -> column -> value).
        Returns how many rows were updated."""
        entity, key_column = METADATA_TABLES[target]
        name = entity.__tablename__
        added = _added_columns(columns)

        updated = 0
        with self.database.engine.begin() as connection:
            add_columns_if_missing(connection, name, added)
            if not columns:
                return 0
            table = reflect(connection, name)
            statement = (
                update(table)
                .where(table.c[key_column] == bindparam("_key"))
                .values({c.name: bindparam(f"_v{i}") for i, c in enumerate(columns)})
            )
            for key, row in values.items():
                params: dict[str, Any] = {"_key": key}
                for index, column in enumerate(columns):
                    params[f"_v{index}"] = row.get(column.name)
                updated += connection.execute(statement, params).rowcount
        return updated

    def read_metadata(self, target: MetadataTarget) -> dict[str, dict[str, Any]]:
        """The columns users added to the table of `target`, for each row"""
        entity, key_column = METADATA_TABLES[target]
        builtin = set(self.builtin_columns(target))
        with self.database.engine.connect() as connection:
            table = reflect(connection, entity.__tablename__)
            extra = [c for c in table.columns if c.name not in builtin]
            if not extra:
                return {}
            rows = connection.execute(select(table.c[key_column], *extra))
            return {row[0]: dict(zip((c.name for c in extra), row[1:])) for row in rows}

    def tier_label_counts(self, tier_name: str) -> dict[str, int]:
        with self.database.open_session() as session:
            stmt = (
                select(AnnotationLabelEntity.label_text, func.count())
                .join(
                    AnnotationTypeEntity,
                    AnnotationLabelEntity.annotation_type_id == AnnotationTypeEntity.id,
                )
                .where(AnnotationTypeEntity.name == tier_name)
                .group_by(AnnotationLabelEntity.label_text)
            )
            return {text: count for text, count in session.execute(stmt)}

    def replace_words(
        self, columns: list[MetadataColumn], rows: list[tuple[str, dict[str, Any]]]
    ) -> int:
        """Makes the word table again, with `columns` added to the word column, and a
        row for each of `rows` (word -> column -> value)"""
        added = _added_columns(columns)
        entity_table = BaseEntity.metadata.tables[WordEntity.__tablename__]
        with self.database.engine.begin() as connection:
            entity_table.drop(connection, checkfirst=True)
            entity_table.create(connection)
            add_columns_if_missing(connection, entity_table.name, added)
            table = reflect(connection, entity_table.name)
            if rows:
                connection.execute(
                    table.insert(),
                    [
                        {
                            "word": word,
                            **{c.name: row.get(c.name) for c in columns},
                        }
                        for word, row in rows
                    ],
                )
        return len(rows)

    def list_tables(self) -> list[str]:
        with self.database.engine.connect() as connection:
            names = [
                name
                for name in inspect(connection).get_table_names()
                if name not in HIDDEN_TABLES
            ]
        first = [name for name in FIRST_TABLES if name in names]
        return first + sorted(name for name in names if name not in first)

    def read_table(self, name: str, limit: int) -> TableData:
        """The first rows of a table, for looking at. A column that points at a row of
        another table shows something readable from that row: the name of a talker or
        of a tier, the file stem of a recording, the time of a node"""
        if name not in self.list_tables():
            raise ValueError(f"The database has no table called {name!r}")
        with self.database.engine.connect() as connection:
            table = reflect(connection, name)
            points_at = {
                fk["constrained_columns"][0]: (
                    fk["referred_table"],
                    fk["referred_columns"][0],
                )
                for fk in inspect(connection).get_foreign_keys(name)
                if len(fk["constrained_columns"]) == 1
            }
            per_table = Counter(ref for ref, _ in points_at.values())

            selected, headers, is_time = [], [], []
            statement_from: Any = table
            for column in table.columns:
                reference = points_at.get(column.name)
                if reference is not None and reference[0] in READABLE_COLUMN:
                    pointed_name, to = reference
                    pointed = reflect(connection, pointed_name).alias()
                    statement_from = statement_from.outerjoin(
                        pointed, pointed.c[to] == column
                    )
                    selected.append(pointed.c[READABLE_COLUMN[pointed_name]])
                    headers.append(
                        pointed_name
                        if per_table[pointed_name] == 1
                        else column.name.removesuffix("_id")
                    )
                    is_time.append(pointed_name == NODE_TABLE)
                else:
                    selected.append(column)
                    headers.append(column.name)
                    is_time.append(name == NODE_TABLE and column.name == "time")

            total = connection.scalar(select(func.count()).select_from(table))
            rows = connection.execute(
                select(*selected).select_from(statement_from).limit(int(limit))
            )
            return TableData(
                name,
                headers,
                [
                    [_three_places(v) if t else v for v, t in zip(row, is_time)]
                    for row in rows
                ],
                int(total or 0),
            )

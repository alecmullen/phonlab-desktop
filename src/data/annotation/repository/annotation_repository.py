import bisect
from dataclasses import replace
from typing import Any

from core.annotation.entity.annotation import (
    Annotation,
    AnnotationLabel,
    AnnotationType,
)
from core.annotation.entity.tier_label import TierLabel
from core.annotation.repository.annotation_repository import AnnotationRepository
from core.import_metadata.entity.metadata import MetadataColumn, MetadataTarget
from core.inspect_database.entity.table_data import TableData
from core.project.entity.recording import Recording, RecordingUpsertResult
from data.annotation.datasource.annotation_datasource import AnnotationDataSource
from data.annotation.entity.annotation_node import AnnotationNodeEntity
from data.annotation.entity.recording import RecordingEntity
from data.annotation.entity.talker import TalkerEntity
from data.annotation.mapping.annotation_mapping import (
    entity_to_annotation,
    entity_to_label,
    entity_to_recording,
    label_to_entity,
    recording_to_entity,
    row_to_tier_label,
    type_to_entity,
)
from data.annotation.mapping.metadata_mapping import (
    metadata_table,
    to_sql_columns,
    to_table_data,
)


class DataAnnotationRepository(AnnotationRepository):
    def __init__(self, local_datasource: AnnotationDataSource):
        self.local_datasource = local_datasource

    def create_annotation(self, file_stem: str) -> int:
        entity = self.local_datasource.find_annotation_by_file_stem(file_stem)
        if entity is not None:
            raise ValueError(
                "Annotation for this file already exists in project database"
            )

        return self.local_datasource.add_annotation(
            RecordingEntity(file_stem=file_stem)
        )

    def create_annotations_if_missing(self, file_stems: list[str]) -> None:
        self.local_datasource.add_annotations_if_missing(file_stems)

    def reset(self) -> str | None:
        return self.local_datasource.reset()

    def close(self) -> None:
        self.local_datasource.close()

    def clear_annotation(self, annotation_id: int) -> None:
        self.local_datasource.clear_annotation(annotation_id)

    def get_annotation_by_id(self, id: int) -> Annotation:
        entity = self.local_datasource.get_annotation_by_id(id)
        return self._with_talkers(entity_to_annotation(entity))

    def _with_talkers(self, annotation: Annotation) -> Annotation:
        """The annotation with the talker of each tier that has one"""
        talkers = self.local_datasource.read_tier_talkers(annotation.get_id())
        if not talkers:
            return annotation
        return replace(
            annotation,
            types=[
                replace(type, talker=talkers.get(type.get_id()))
                for type in annotation.types
            ],
        )

    def list_type_names(self) -> list[str]:
        return self.local_datasource.list_tier_names()

    def find_annotation_by_file_stem(self, file_stem: str) -> Annotation | None:
        entity = self.local_datasource.find_annotation_by_file_stem(file_stem)
        if entity is not None:
            return self._with_talkers(entity_to_annotation(entity))
        else:
            return None

    def create_node(
        self, annotation_id: int, time: float, same_threshold: float = 0.0
    ) -> tuple[int, float]:
        node = self.local_datasource.find_node_by_time(
            annotation_id, time, same_threshold
        )
        if node is None:
            node = self.local_datasource.add_node(
                AnnotationNodeEntity(annotation_id=annotation_id, time=time)
            )
        return (node.id, node.time)

    def create_nodes(
        self, annotation_id: int, nodes: list[float], same_threshold: float = 0.0
    ) -> dict[int, float]:
        existing = self.local_datasource.list_nodes(annotation_id)
        existing_times = [node.time for node in existing]

        node_entities = []
        for time in nodes:
            node_entity = None
            idx = bisect.bisect_left(existing_times, time - same_threshold)
            if idx < len(existing) and existing_times[idx] <= time + same_threshold:
                node_entity = existing[idx]
            if node_entity is None:
                node_entity = AnnotationNodeEntity(
                    annotation_id=annotation_id, time=time
                )
            node_entities.append(node_entity)

        node_entities = self.local_datasource.add_nodes(node_entities)
        return {node.id: node.time for node in node_entities}

    def update_node(self, node_id: int, time: float):
        self.local_datasource.update_node(AnnotationNodeEntity(id=node_id, time=time))

    def delete_node(self, node_id: int):
        self.local_datasource.delete_node(node_id)

    def delete_nodes_if_no_labels(self, ids: list[int]) -> list[int]:
        return self.local_datasource.delete_nodes_if_no_labels(ids)

    def create_types(self, annotation_id: int, types: list[AnnotationType]):
        type_entities = [type_to_entity(type) for type in types]
        for entity in type_entities:
            entity.annotation_id = annotation_id
        self.local_datasource.add_types(type_entities)
        talkers = {type.type: type.talker for type in types if type.talker}
        if talkers:
            self.local_datasource.set_tier_talkers(annotation_id, talkers)

    def create_label(self, label: AnnotationLabel, type_id: int) -> AnnotationLabel:
        entity = label_to_entity(label)
        entity.annotation_type_id = type_id
        entity = self.local_datasource.add_label(entity)
        return entity_to_label(entity)

    def update_label(self, label: AnnotationLabel):
        entity = label_to_entity(label)
        self.local_datasource.merge_label(entity)

    def delete_label(self, label: AnnotationLabel):
        entity = label_to_entity(label)
        self.local_datasource.delete_label(entity)

    def find_labels_by_tier_name(
        self, tier_name: str, file_stem: str | None = None
    ) -> list[TierLabel]:
        rows = self.local_datasource.find_labels_by_tier_name(tier_name, file_stem)
        return [row_to_tier_label(row) for row in rows]

    def upsert_recordings(
        self, recordings: list[Recording], remove_others: bool = True
    ) -> RecordingUpsertResult:
        all_talkers = [
            TalkerEntity(name=name)
            for recording in recordings
            for name in [*recording.talkers, *recording.channel_talkers.values()]
        ]
        talker_entities = self.local_datasource.upsert_talkers(all_talkers)
        entities = [
            recording_to_entity(recording, talker_entities) for recording in recordings
        ]
        return self.local_datasource.upsert_recordings(entities, remove_others)

    def list_recordings(self) -> list[Recording]:
        channels = self.local_datasource.list_channels()
        return [
            entity_to_recording(entity, channels.get(entity.id, []))
            for entity in self.local_datasource.list_recordings()
        ]

    def list_talkers(self) -> list[str]:
        return self.local_datasource.list_talkers()

    def builtin_columns(self, target: MetadataTarget) -> list[str]:
        entity, _ = metadata_table(target)
        return self.local_datasource.builtin_columns(entity)

    def add_metadata(
        self,
        target: MetadataTarget,
        columns: list[MetadataColumn],
        values: dict[str, dict[str, Any]],
    ) -> int:
        return self.local_datasource.add_metadata(
            *metadata_table(target), to_sql_columns(columns), values
        )

    def read_metadata(self, target: MetadataTarget) -> dict[str, dict[str, Any]]:
        return self.local_datasource.read_metadata(*metadata_table(target))

    def tier_label_counts(self, tier_name: str) -> dict[str, int]:
        return self.local_datasource.tier_label_counts(tier_name)

    def replace_words(
        self, columns: list[MetadataColumn], rows: list[tuple[str, dict[str, Any]]]
    ) -> int:
        return self.local_datasource.replace_words(to_sql_columns(columns), rows)

    def list_tables(self) -> list[str]:
        return self.local_datasource.list_tables()

    def read_table(self, name: str, limit: int) -> TableData:
        table = self.local_datasource.read_table(name, limit)
        return to_table_data(table)

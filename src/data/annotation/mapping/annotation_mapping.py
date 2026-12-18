from sqlalchemy import Row

from core.annotation.entity.annotation import (
    Annotation,
    AnnotationLabel,
    AnnotationType,
)
from core.annotation.entity.tier_label import TierLabel
from core.project.entity.recording import Recording
from data.annotation.entity.annotation_label import AnnotationLabelEntity
from data.annotation.entity.annotation_type import AnnotationTypeEntity
from data.annotation.entity.recording import RecordingEntity
from data.annotation.entity.recording_channel import RecordingChannelEntity
from data.annotation.entity.recording_talker import RecordingTalkerEntity
from data.annotation.entity.talker import TalkerEntity


def entity_to_annotation(entity: RecordingEntity) -> Annotation:
    return Annotation(
        {node_entity.id: node_entity.time for node_entity in entity.nodes},
        [entity_to_type(type_entity) for type_entity in entity.types],
        entity.id,
    )


def entity_to_type(entity: AnnotationTypeEntity) -> AnnotationType:
    return AnnotationType(
        entity.name, [entity_to_label(label) for label in entity.labels], entity.id
    )


def entity_to_label(entity: AnnotationLabelEntity) -> AnnotationLabel:
    return AnnotationLabel(
        entity.start_node_id, entity.end_node_id, entity.label_text, entity.id
    )


def type_to_entity(type: AnnotationType) -> AnnotationTypeEntity:
    entity = AnnotationTypeEntity(
        name=type.type, labels=[label_to_entity(label) for label in type.labels]
    )
    if type.id is not None:
        entity.id = type.id
    return entity


def label_to_entity(label: AnnotationLabel) -> AnnotationLabelEntity:
    entity = AnnotationLabelEntity(
        start_node_id=label.s_node, end_node_id=label.e_node, label_text=label.label
    )
    if label.id is not None:
        entity.id = label.id
    return entity


def row_to_tier_label(row: Row) -> TierLabel:
    file_stem, tier_name, id, text, s_node, e_node, start, end = row
    return TierLabel(
        file_stem, tier_name, AnnotationLabel(s_node, e_node, text, id), start, end
    )


def entity_to_recording(
    entity: RecordingEntity, channels: list[RecordingChannelEntity]
) -> Recording:
    """The recording an annotation row describes, given its channel rows. The links
    to talkers have to be loaded"""
    return Recording(
        file_stem=entity.file_stem,
        audio_file=entity.audio_file,
        annotation_file=entity.annotation_file,
        channel_files={row.channel: row.audio_file for row in channels},
        channel_talkers={
            row.channel: row.talker.name for row in channels if row.talker is not None
        },
        data_files=dict(entity.data_files or {}),
        video_file=entity.video_file,
        media_offset=entity.media_offset,
        target_talker=entity.target_talker,
        talkers=[link.talker.name for link in entity.talkers],
        fields=dict(entity.fields or {}),
    )


def recording_to_entity(
    recording: Recording, talkers: dict[str, TalkerEntity]
) -> RecordingEntity:
    return RecordingEntity(
        file_stem=recording.file_stem,
        audio_file=recording.audio_file,
        annotation_file=recording.annotation_file,
        channel_files=[
            RecordingChannelEntity(
                channel=channel,
                audio_file=path,
                talker=talkers[recording.channel_talkers[channel]]
                if channel in recording.channel_talkers
                else None,
            )
            for channel, path in recording.channel_files.items()
        ],
        data_files=recording.data_files,
        video_file=recording.video_file,
        media_offset=recording.media_offset,
        target_talker=recording.target_talker,
        talkers=[
            RecordingTalkerEntity(talker=talkers[name])
            for name in dict.fromkeys(recording.talkers)
        ],
        fields=recording.fields,
    )


def set_recording_columns(existing: RecordingEntity, new: RecordingEntity):
    existing.audio_file = new.audio_file
    existing.annotation_file = new.annotation_file
    existing.data_files = dict(new.data_files or {})
    existing.fields = dict(new.fields or {})
    existing.video_file = new.video_file
    existing.media_offset = new.media_offset
    existing.target_talker = new.target_talker

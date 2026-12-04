from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from data.annotation.entity.annotation_label import AnnotationLabelEntity
from data.annotation.entity.talker import TalkerEntity
from data.base.base_entity import BaseEntity


class AnnotationTypeEntity(BaseEntity):
    __tablename__ = "annotation_type"

    id: Mapped[int] = mapped_column(primary_key=True)
    annotation_id: Mapped[int] = mapped_column(ForeignKey("recording.id"))
    name: Mapped[str] = mapped_column(String(255))
    # who produced the tier, when its source says
    talker_id: Mapped[int | None] = mapped_column(
        ForeignKey("talker.id"), nullable=True
    )

    talker: Mapped[TalkerEntity | None] = relationship()

    labels: Mapped[list[AnnotationLabelEntity]] = relationship(
        cascade="all, delete-orphan"
    )

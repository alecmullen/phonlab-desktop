from sqlalchemy.orm import Mapped, mapped_column

from data.base.base_entity import BaseEntity

# The version of the schema the entities define. It goes up when a change to the
# schema would break a script (or an older app) that knows the one before. A database
# that has no version was made before versions were kept, and is version 1.
SCHEMA_VERSION = 1


class SchemaInfoEntity(BaseEntity):
    """What the database says about itself: the version of the schema it was made
    with. It has one row."""

    __tablename__ = "schema_info"

    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[int] = mapped_column()

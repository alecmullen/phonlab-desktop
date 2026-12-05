from dataclasses import dataclass, field
from typing import Any, Literal

# `core` columns are the ones the schema gives every project; `added` ones are the
# researcher's (the `age` of a talker, the `pos` of a word)
ColumnKind = Literal["core", "added"]


@dataclass(frozen=True)
class TableColumn:
    """A column of a table of the project database: its name, the type the database
    declares for it, and whether it is one every project has or one added"""

    name: str
    type: str
    kind: ColumnKind


@dataclass(frozen=True)
class TableRows:
    """Rows read from the project database, each with a value for every column"""

    columns: list[str]
    rows: list[tuple[Any, ...]] = field(default_factory=list)

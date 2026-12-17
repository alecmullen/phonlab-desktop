from dataclasses import dataclass
from typing import Any


@dataclass
class TableInfo:
    name: str
    columns: list[str]
    rows: list[list[Any]]
    n_rows: int

from dataclasses import dataclass, field

from ui.base.state import State


@dataclass(frozen=True)
class SeriesColumnState(State):
    """A column of a time-series file, with what its numbers come to, for the user
    to tell what it holds and name it; the median and range are empty for a column
    with no numbers"""

    name: str
    median: str = ""
    value_range: str = ""


@dataclass(frozen=True)
class SeriesFormatState(State):
    """A text file of time-series data as it reads, for the user to check. The
    delimiter is "\\t", "," or " " (spaces)."""

    file_name: str = ""
    delimiter: str = " "
    skip: int = 0
    time_column: int = 0
    columns: list[SeriesColumnState] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    n_rows: int = 0
    problem: str = ""

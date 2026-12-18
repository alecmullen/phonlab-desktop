from dataclasses import dataclass

from core.text_table.delimited_text import WHITESPACE


@dataclass(frozen=True)
class SeriesFormat:
    """How a text file of time-series data is laid out: its `delimiter` (a tab, a
    comma, or WHITESPACE, any run of spaces), the number of lines to `skip` before
    the data, a name for each column (from the file's line of names, or given),
    and which column is the time, in seconds"""

    delimiter: str = WHITESPACE
    skip: int = 0
    names: tuple[str, ...] = ()
    time_column: int = 0

from typing import Any

from core.read_tiers.annotation_table import load_table, table_labels
from core.read_tiers.table_format import TableFormat
from core.text_table.delimited_text import audio_duration


def read_tier_table(
    path: str,
    tier_name: str,
    audio_path: str | None = None,
    table: TableFormat | None = None,
) -> dict[str, Any]:
    """Reads a text file of labelled intervals, as a table, into a tier called
    `tier_name` in the form of the TextGrid reader: a dict with a `name` and `labels`,
    a list of (begin, end, text) tuples with the times in seconds. `table` says how to
    read the file (its delimiter, the columns...); without it that is worked out from
    the file and the length of the audio file `audio_path`. Raises ValueError for a file
    that cannot be read as a tier."""
    loaded = load_table(path, audio_path, table)
    return {
        "name": tier_name,
        "labels": table_labels(loaded, audio_duration(audio_path)),
    }

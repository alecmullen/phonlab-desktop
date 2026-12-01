from dataclasses import dataclass, field


@dataclass(frozen=True)
class TableImportResult:
    """What adding a table of talker or word information did.

    Attributes
    ----------

    rows : int
        Rows of the table that went into the database (talkers that got values, words
        stored).

    columns : list of str
        The columns added or updated. Names are made safe for the database (`Age (years)`
        becomes `Age_years`), so they may differ from the table's headers.

    duplicates : int
        Rows that repeat an earlier one.

    n_unmatched_rows : int
        How many rows name nothing in the project (talkers it lacks; words the tier
        lacks).

    unmatched_rows : list of str
        The first 50 of them.

    n_missing : int
        How many talkers, or words of the tier, the table lacks.

    missing : list of str
        The first 50 of them (words, most frequent first)."""

    rows: int = 0
    columns: list[str] = field(default_factory=list)
    duplicates: int = 0
    n_unmatched_rows: int = 0
    unmatched_rows: list[str] = field(default_factory=list)
    n_missing: int = 0
    missing: list[str] = field(default_factory=list)

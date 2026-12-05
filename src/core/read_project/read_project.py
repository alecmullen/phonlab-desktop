"""Use cases that read the project database for analysis, as pandas DataFrames: its
recordings, talkers and words with the columns a researcher added, the tiers of the
annotations and their labels with their times. Nothing is changed."""

import json
from collections.abc import Sequence

import numpy as np
import pandas as pd

from core.base.use_case_sync import UseCaseSync
from core.project.entity.project_error import ProjectError
from core.read_project.entity.project_table import TableColumn, TableRows
from core.read_project.repository.project_reader import ProjectReader

# the times of two labels are the same when they are this close (seconds)
TIME_TOLERANCE = 1e-9

Names = str | Sequence[str] | None


def as_frame(table: TableRows) -> pd.DataFrame:
    return pd.DataFrame(table.rows, columns=table.columns)


class ReadTableColumns(UseCaseSync[list[TableColumn]]):
    """The columns of a table, and whether each is one every project has or one the
    researcher added. Raises ProjectError if the project has no such table"""

    def __init__(self, project_reader: ProjectReader):
        self.project_reader = project_reader

    def __call__(self, table: str) -> list[TableColumn]:
        try:
            return self.project_reader.table_columns(table)
        except ValueError as error:
            raise ProjectError(str(error)) from error


class ReadProjectTable(UseCaseSync[pd.DataFrame]):
    """Every row of a table with all its columns (the talkers with their `age`...).
    Raises ProjectError if the project has no such table"""

    def __init__(self, project_reader: ProjectReader):
        self.project_reader = project_reader

    def __call__(self, table: str) -> pd.DataFrame:
        try:
            return as_frame(self.project_reader.read_rows(table))
        except ValueError as error:
            raise ProjectError(str(error)) from error


class ReadRecordings(UseCaseSync[pd.DataFrame]):
    """The recordings, with `data_files` as dicts. With `fields`, the variables taken
    from folder and file names (`dialect`, `session`...) are columns of their own (one
    named like a column the table has is called `<name>_field`); otherwise the
    `fields` column holds them as dicts"""

    def __init__(self, project_reader: ProjectReader):
        self.project_reader = project_reader

    def __call__(self, fields: bool = True) -> pd.DataFrame:
        table = as_frame(self.project_reader.read_rows("recording"))
        table["data_files"] = table["data_files"].map(_as_dict)
        parsed = table["fields"].map(_as_dict)
        table = table.drop(columns="fields")
        if not fields:
            table["fields"] = parsed
            return table
        names = list(dict.fromkeys(name for row in parsed for name in row))
        for name in names:
            column = f"{name}_field" if name in table.columns else name
            table[column] = [row.get(name) for row in parsed]
        return table


class ReadRecordingTalkers(UseCaseSync[pd.DataFrame]):
    """Who is in which recording: `recording` and `talker`"""

    def __init__(self, project_reader: ProjectReader):
        self.project_reader = project_reader

    def __call__(self) -> pd.DataFrame:
        return as_frame(self.project_reader.recording_talkers())


class ReadTiers(UseCaseSync[pd.DataFrame]):
    """The tiers of every recording: `recording`, `tier`, `talker` (who made the tier,
    where its source said) and `n_labels`"""

    def __init__(self, project_reader: ProjectReader):
        self.project_reader = project_reader

    def __call__(self) -> pd.DataFrame:
        return as_frame(self.project_reader.tiers())


class ReadLabels(UseCaseSync[pd.DataFrame]):
    """The labels, one row each: `recording`, `tier`, `talker`, `t1`, `t2` and
    `label`, limited to the tiers, talkers and recordings given. Raises ProjectError
    if one named is not in the project (the message lists what is)"""

    def __init__(self, project_reader: ProjectReader):
        self.project_reader = project_reader

    def __call__(
        self, tier: Names = None, talker: Names = None, recording: Names = None
    ) -> pd.DataFrame:
        tiers = as_frame(self.project_reader.tiers())
        if talker is not None and tiers.talker.isna().all():
            raise ProjectError(
                "No tier of this project says who made it, so labels cannot be "
                "limited to a talker"
            )
        stems = as_frame(self.project_reader.read_rows("recording")).file_stem
        talkers = as_frame(self.project_reader.read_rows("talker")).name
        return as_frame(
            self.project_reader.labels(
                tiers=_known(tier, list(dict.fromkeys(tiers.tier)), "tier"),
                recordings=_known(recording, list(stems), "recording"),
                talkers=_known(talker, list(talkers), "talker"),
            )
        )


class CountLabelsWithin(UseCaseSync[pd.DataFrame]):
    """The labels of tier `outer` with `n_<inner>`, how many labels of tier `inner`
    of the same recording begin and end inside each (`outer="word", inner="phone"`
    gives the number of phones of each word)"""

    def __init__(self, read_labels: ReadLabels):
        self.read_labels = read_labels

    def __call__(self, outer: str, inner: str) -> pd.DataFrame:
        outer_labels = self.read_labels(tier=outer)
        inner_labels = self.read_labels(tier=inner)
        counts = pd.Series(0, index=outer_labels.index, dtype="int64")
        for name, group in outer_labels.groupby("recording", sort=False):
            inside = inner_labels[inner_labels.recording == name].sort_values("t1")
            starts = inside.t1.to_numpy()
            ends = inside.t2.to_numpy()
            first = np.searchsorted(
                starts, group.t1.to_numpy() - TIME_TOLERANCE, "left"
            )
            last = np.searchsorted(
                starts, group.t2.to_numpy() + TIME_TOLERANCE, "right"
            )
            counts[group.index] = [
                int(np.count_nonzero(ends[a:b] <= end + TIME_TOLERANCE))
                for a, b, end in zip(first, last, group.t2, strict=True)
            ]
        return outer_labels.assign(**{f"n_{inner}": counts})


class ReadWords(UseCaseSync[pd.DataFrame]):
    """The labels of a tier of words joined with the project's word table (its
    `freq`, `pos`...; empty for a word the table lacks; words are matched as
    written). With `count`, the labels of that tier within each word are counted
    (`count="phone"` adds `n_phone`). Raises ProjectError if the project has no word
    table, or no such tier"""

    def __init__(
        self,
        project_reader: ProjectReader,
        read_labels: ReadLabels,
        count_labels_within: CountLabelsWithin,
    ):
        self.project_reader = project_reader
        self.read_labels = read_labels
        self.count_labels_within = count_labels_within

    def __call__(self, tier: str = "word", count: str | None = None) -> pd.DataFrame:
        if "word" not in self.project_reader.list_tables():
            raise ProjectError(
                "The project has no word table; add one in the app with "
                "Project > Add New Files… > words"
            )
        labels = (
            self.read_labels(tier=tier)
            if count is None
            else self.count_labels_within(tier, count)
        )
        table = as_frame(self.project_reader.read_rows("word")).drop(columns="id")
        return labels.merge(
            table, how="left", left_on="label", right_on="word", suffixes=("", "_word")
        ).drop(columns="word")


def _as_dict(value: object) -> dict:
    """A JSON column's value, which the database may give as text"""
    if isinstance(value, str):
        return json.loads(value) if value else {}
    return dict(value) if isinstance(value, dict) else {}


def _known(wanted: Names, available: list[str], what: str) -> list[str] | None:
    if wanted is None:
        return None
    names = [wanted] if isinstance(wanted, str) else list(wanted)
    missing = [name for name in names if name not in available]
    if missing:
        raise ProjectError(f"The project has no {what} {missing}; it has {available}")
    return names

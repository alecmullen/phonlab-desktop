"""Open the project database for analysis: a Project answers what it holds as pandas
DataFrames, with the use cases of this folder."""

from dataclasses import asdict
from pathlib import Path
from types import TracebackType
from typing import Self

import pandas as pd

from core.base.use_case_sync import UseCaseSync
from core.project.constants import PROJECT_DATABASE_FILENAME
from core.project.corpus import CorpusInfo, load_corpus
from core.project.entity.project_error import ProjectError
from core.project.repository.project_databases import ProjectDatabases
from core.read_project.read_project import (
    CountLabelsWithin,
    Names,
    ReadLabels,
    ReadProjectTable,
    ReadRecordings,
    ReadRecordingTalkers,
    ReadTableColumns,
    ReadTiers,
    ReadWords,
)
from core.read_project.repository.project_reader import ProjectReader


class OpenProject(UseCaseSync["Project"]):
    def __init__(self, project_databases: ProjectDatabases):
        self.project_databases = project_databases

    def __call__(self, path: str | Path) -> "Project":
        """Open the database of a project for reading.

        The database is opened read only, so this is safe to do while the desktop app has
        the project open.

        Parameters
        ----------

        path : path-like
            The project folder, or the `phonlab.db` file in it.

        Returns
        -------

        project : Project
            Use it as a context manager (`with open_project(...) as project:`) to have the
            database closed when you are done, or call `Project.close()`.

        Raises
        ------

        ProjectError
            If there is no database at `path`, the file is not a project database, or it
            was made by a newer version of phonlab than this one.

        Examples
        --------

        >>> with open_project("my_corpus") as project:  # doctest: +SKIP
        ...     words = project.words(count="phone")
        ...     words.groupby("n_phone").t2.count()"""
        folder = Path(path)
        if folder.name == PROJECT_DATABASE_FILENAME and folder.is_file():
            folder = folder.parent
        if not (folder / PROJECT_DATABASE_FILENAME).is_file():
            raise ProjectError(
                f"There is no project database at {folder / PROJECT_DATABASE_FILENAME}"
            )
        return Project(folder, self.project_databases.open_reader(folder))


class Project:
    """The project database (`phonlab.db`) of a project, as DataFrames.

    Made by `open_project`. The database is opened read only. A `Project` is a context
    manager that closes the database when its block ends.

    Attributes
    ----------

    file : pathlib.Path
        The database file.

    schema_version : int
        The version of the schema the database was made with.

    Examples
    --------

    >>> with open_project("my_corpus") as project:  # doctest: +SKIP
    ...     project.tiers()
    ...     project.labels(tier="word", talker="Ann")"""

    def __init__(self, folder: Path, reader: ProjectReader):
        self.folder = folder
        self.file = folder / PROJECT_DATABASE_FILENAME
        self.reader = reader
        self.schema_version = reader.schema_version()
        self._read_labels = ReadLabels(reader)
        self._count_within = CountLabelsWithin(self._read_labels)
        self._read_table = ReadProjectTable(reader)

    def close(self) -> None:
        """Close the database."""
        self.reader.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def tables(self) -> list[str]:
        """The names of the tables of the database.

        Returns
        -------

        tables : list of str"""
        return self.reader.list_tables()

    def columns(self, table: str) -> pd.DataFrame:
        """The columns of a table, and whether each is one every project has or one added.

        Parameters
        ----------

        table : str
            A name from `tables()`.

        Returns
        -------

        columns : pandas.DataFrame
            One row per column: `name`, `type` and `kind` (see `TableColumn`).

        Raises
        ------

        ProjectError
            If the project has no such table."""
        return pd.DataFrame(
            [asdict(column) for column in ReadTableColumns(self.reader)(table)],
            columns=["name", "type", "kind"],
        )

    def has_table(self, table: str) -> bool:
        """Whether the database has a table.

        Parameters
        ----------

        table : str

        Returns
        -------

        has : bool"""
        return table in self.tables()

    def has_column(self, table: str, column: str) -> bool:
        """Whether a table has a column; false if there is no such table.

        Use it before using a column that only some projects have (`pos` in the word table,
        `age` in the talker table).

        Parameters
        ----------

        table : str

        column : str

        Returns
        -------

        has : bool"""
        return self.has_table(table) and column in set(self.columns(table).name)

    def table(self, name: str) -> pd.DataFrame:
        """Every row of a table, with all its columns.

        Parameters
        ----------

        name : str
            A name from `tables()`.

        Returns
        -------

        rows : pandas.DataFrame

        Raises
        ------

        ProjectError
            If the project has no such table."""
        return self._read_table(name)

    def tier_names(self) -> list[str]:
        """The distinct names of the tiers, in the order they first appear.

        Returns
        -------

        names : list of str"""
        return list(dict.fromkeys(self.tiers().tier))

    def recordings(self, fields: bool = True) -> pd.DataFrame:
        """The recordings of the project.

        Parameters
        ----------

        fields : bool (default True)
            Make the variables taken from folder and file names (`dialect`, `session`...)
            columns of their own. One named like a column the table has is called
            `<name>_field`. If False the table's `fields` column holds them as JSON text.

        Returns
        -------

        recordings : pandas.DataFrame
            One row per recording with every column of the table: `file_stem`, `audio_file`,
            `annotation_file`, `data_files`, `video_file`, `media_offset`, `target_talker`, and the
            columns added to the project."""
        return ReadRecordings(self.reader)(fields)

    def talkers(self) -> pd.DataFrame:
        """The talkers of the project.

        Returns
        -------

        talkers : pandas.DataFrame
            One row per talker: `id`, `name` and any columns added from a table of talker
            information (`age`, `sex`...)."""
        return self._read_table("talker")

    def recording_talkers(self) -> pd.DataFrame:
        """Who is in which recording.

        Returns
        -------

        recording_talkers : pandas.DataFrame
            `recording` (the file stem) and `talker`, one row for each talker of each
            recording, in the order they were recorded."""
        return ReadRecordingTalkers(self.reader)()

    def tiers(self) -> pd.DataFrame:
        """The tiers of the annotations of every recording.

        Returns
        -------

        tiers : pandas.DataFrame
            One row per tier of each recording: `recording`, `tier`, `talker` (who made the
            tier, where the source file said; empty otherwise) and `n_labels`."""
        return ReadTiers(self.reader)()

    def labels(
        self, tier: Names = None, talker: Names = None, recording: Names = None
    ) -> pd.DataFrame:
        """The labels of the annotations, one row each.

        Parameters
        ----------

        tier : str or sequence of str, optional
            Only the labels of these tiers.

        talker : str or sequence of str, optional
            Only the labels of tiers made by these talkers.

        recording : str or sequence of str, optional
            Only the labels of these recordings (file stems).

        Returns
        -------

        labels : pandas.DataFrame
            `recording`, `tier`, `talker`, `t1` and `t2` (start and end, seconds) and
            `label`.

        Raises
        ------

        ProjectError
            If a tier, talker or recording named is not in the project (the message lists
            what is), or a talker is asked for and no tier of the project has one."""
        return self._read_labels(tier, talker, recording)

    def count_within(self, outer: str, inner: str) -> pd.DataFrame:
        """The labels of one tier with how many labels of another lie within each.

        `count_within("word", "phone")` gives the number of phones of each word. A label of
        `inner` is within one of `outer` of the same recording if it begins and ends inside
        it.

        Parameters
        ----------

        outer : str
            The tier whose labels are returned.

        inner : str
            The tier to count.

        Returns
        -------

        labels : pandas.DataFrame
            The labels of `outer`, as `labels()` gives them, and the column `n_<inner>`.

        Raises
        ------

        ProjectError
            If either tier is not in the project."""
        return self._count_within(outer, inner)

    def words(self, tier: str = "word", count: str | None = None) -> pd.DataFrame:
        """The labels of a tier joined with the project's word table.

        The word table (made with `import_words`) says what the researcher knows about each
        word, such as its frequency and part of speech.

        Parameters
        ----------

        tier : str (default "word")
            The tier of words.

        count : str, optional
            A tier whose labels to count within each word (`count="phone"` adds `n_phone`).

        Returns
        -------

        words : pandas.DataFrame
            The columns `labels()` gives, then those of the word table (`freq`, `pos`...),
            empty for a word the table lacks. Words are matched as written, so case counts.

        Raises
        ------

        ProjectError
            If the project has no word table, or no such tier.

        Examples
        --------

        >>> words = project.words(count="phone")  # doctest: +SKIP
        >>> words["duration"] = words.t2 - words.t1  # doctest: +SKIP
        >>> words.groupby(["n_phone", "pos"]).duration.mean()  # doctest: +SKIP"""
        return ReadWords(self.reader, self._read_labels, self._count_within)(
            tier, count
        )

    def corpus(self) -> CorpusInfo:
        """What the project says about the corpus as a whole.

        Returns
        -------

        info : dict
            The `[corpus]` section of the project's `phonlab.toml`: `title`, `creator`
            (a list when there are several), `doi`... whatever the project gives. Empty
            if there is none."""
        return load_corpus(self.folder)

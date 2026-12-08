"""Make the project's word table from a script: a table (a DataFrame or a CSV file) with a
row for each word, whose other columns (`pos`, `freq`...) become columns of the word
table, which `Project.words()` joins to the labels of a tier."""

from pathlib import Path

from core.base.use_case_sync import UseCaseSync
from core.import_metadata.entity.metadata_table import MetadataTable
from core.import_metadata.entity.table_import_result import TableImportResult
from core.import_metadata.read_metadata_csv import (
    Table,
    key_column,
    read_table,
    wanted_columns,
)
from core.import_words.import_words import ImportWords
from core.import_words.match_words import MatchWords
from core.project.entity.project_error import ProjectError
from core.project.import_project import folder_of
from core.project.repository.project_databases import ProjectDatabases

MAX_LISTED = 50


class ImportWordTable(UseCaseSync[TableImportResult]):
    def __init__(self, project_databases: ProjectDatabases):
        self.project_databases = project_databases

    def __call__(
        self,
        path: str | Path,
        table: Table,
        tier: str = "word",
        key: str | None = None,
        columns: list[str] | None = None,
    ) -> TableImportResult:
        """Make the project's word table from a table of words and what is known about them.

        The first column has the words and the others become columns of the word table
        (`pos`, `freq`...), typed `INTEGER`, `REAL` or `TEXT` from their values. A word table
        the project already has is replaced. `Project.words()` then joins it to the labels
        of a tier.

        Parameters
        ----------

        path : path-like
            The project folder.

        table : pandas.DataFrame or path-like
            A DataFrame, or a CSV file (comma, semicolon, tab or bar delimited) whose first
            row names the columns.

        tier : str (default "word")
            The tier whose labels the words are compared with. They are compared as written,
            so case counts.

        key : str, optional
            The column that has the words. The first by default. A word several rows have is
            taken from the first.

        columns : list of str, optional
            Which of the other columns to add. All by default.

        Returns
        -------

        result : TableImportResult
            Includes the words of the table that the tier lacks and the words of the tier
            that the table lacks.

        Raises
        ------

        ProjectError
            If the folder has no project database, the project has no such tier (nothing
            is changed), the table cannot be read, or `key` or a column named is not in it."""

        data = read_table(table)
        key = key_column(data, key)
        sources = wanted_columns(data, key, columns)
        # the use cases take the words from the first column
        order = [key, *(h for h in data.headers if h != key)]
        data = MetadataTable(
            order, [[row[data.headers.index(h)] for h in order] for row in data.rows]
        )
        with self.project_databases.writing(folder_of(path)) as repository:
            in_tier = repository.tier_label_counts(tier)
            if not in_tier:
                tiers = list(dict.fromkeys(repository.list_type_names()))
                raise ProjectError(f"The project has no tier {tier!r}; it has {tiers}")
            match = MatchWords(repository)(data, tier)
            import_words_ = ImportWords(repository)
            plans = import_words_.plan_columns(
                data, {source: source for source in sources}
            )
            imported = import_words_(data, plans)
        words = list(dict.fromkeys(row[0] for row in data.rows if row[0] != ""))
        extra = [word for word in words if word not in in_tier]
        absent = sorted(
            match.unmatched, key=lambda word: (-match.unmatched[word], word)
        )
        return TableImportResult(
            rows=imported.n_rows,
            columns=imported.columns,
            duplicates=match.n_duplicates,
            n_unmatched_rows=len(extra),
            unmatched_rows=extra[:MAX_LISTED],
            n_missing=len(absent),
            missing=absent[:MAX_LISTED],
        )

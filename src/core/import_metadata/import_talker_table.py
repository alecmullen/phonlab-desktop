"""Add what a researcher knows about talkers to the project database from a script: a
table (a DataFrame or a CSV file) with a row for each talker, whose other columns become
columns of the talker table. The columns are the researcher's (`age`, `sex`...);
docs/database-schema.md suggests names for the usual ones."""

from pathlib import Path

from core.base.use_case_sync import UseCaseSync
from core.import_metadata.entity.metadata import MetadataTarget
from core.import_metadata.entity.table_import_result import TableImportResult
from core.import_metadata.import_metadata import ImportMetadata
from core.import_metadata.match_metadata import MatchMetadata
from core.import_metadata.read_metadata_csv import (
    Table,
    key_column,
    read_table,
    wanted_columns,
)
from core.project.import_project import folder_of
from core.project.repository.project_databases import ProjectDatabases

MAX_LISTED = 50


class ImportTalkerTable(UseCaseSync[TableImportResult]):
    def __init__(self, project_databases: ProjectDatabases):
        self.project_databases = project_databases

    def __call__(
        self,
        path: str | Path,
        table: Table,
        key: str | None = None,
        columns: list[str] | None = None,
    ) -> TableImportResult:
        """Add what a table says about talkers to the project database.

        The columns of the table become columns of the talker table (`age`, `sex`...). A
        column the database already has is updated. Empty cells stay empty.

        Parameters
        ----------

        path : path-like
            The project folder.

        table : pandas.DataFrame or path-like
            A DataFrame, or a CSV file (comma, semicolon, tab or bar delimited) whose first
            row names the columns.

        key : str, optional
            The column that names the talker. The first by default. Case and surrounding
            spaces do not matter. If several rows name a talker the last is used.

        columns : list of str, optional
            Which of the other columns to add. All by default.

        Returns
        -------

        result : TableImportResult
            Includes the rows that matched no talker and the talkers the table lacks.

        Raises
        ------

        ProjectError
            If the folder has no project database, the table cannot be read, or `key` or a
            column named is not in it.

        Examples
        --------

        >>> import_talkers("my_corpus", "talkers.csv")  # doctest: +SKIP"""

        data = read_table(table)
        key = key_column(data, key)
        sources = wanted_columns(data, key, columns)
        with self.project_databases.writing(folder_of(path)) as repository:
            match = MatchMetadata(repository)(data, MetadataTarget.TALKER, key)
            import_metadata = ImportMetadata(repository)
            plans = import_metadata.plan_columns(
                data, MetadataTarget.TALKER, {source: source for source in sources}
            )
            imported = import_metadata(data, match, plans)
            talkers = repository.list_talkers()
        matched = set(match.matches.values())
        missing = sorted(set(talkers) - matched)
        return TableImportResult(
            rows=len(matched),
            columns=imported.columns,
            duplicates=match.n_duplicates,
            n_unmatched_rows=len(match.unmatched_values),
            unmatched_rows=match.unmatched_values[:MAX_LISTED],
            n_missing=len(missing),
            missing=missing[:MAX_LISTED],
        )

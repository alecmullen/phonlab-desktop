from typing import Protocol

from core.read_project.entity.project_table import TableColumn, TableRows


class ProjectReader(Protocol):
    """Reads what the project database holds, for analysis. Nothing is changed."""

    def schema_version(self) -> int:
        """The version of the schema the database was made with"""
        ...

    def list_tables(self) -> list[str]: ...

    def table_columns(self, table: str) -> list[TableColumn]:
        """Raises ValueError if the database has no such table"""
        ...

    def read_rows(self, table: str) -> TableRows:
        """Every row of a table, with all its columns, in the order they were
        added. Raises ValueError if the database has no such table"""
        ...

    def recording_talkers(self) -> TableRows:
        """`recording` (file stem) and `talker` (name), a row for each talker of
        each recording, in the order they were recorded"""
        ...

    def tiers(self) -> TableRows:
        """`recording`, `tier`, `talker` and `n_labels`, a row for each tier of
        each recording"""
        ...

    def labels(
        self,
        tiers: list[str] | None = None,
        recordings: list[str] | None = None,
        talkers: list[str] | None = None,
    ) -> TableRows:
        """`recording`, `tier`, `talker`, `t1`, `t2` and `label`, a row for each
        label, limited to the tiers, recordings and talkers given"""
        ...

    def close(self) -> None: ...

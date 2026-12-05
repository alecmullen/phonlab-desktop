from core.read_project.entity.project_table import TableColumn, TableRows
from core.read_project.repository.project_reader import ProjectReader
from data.project.datasource.project_datasource import ProjectDataSource


class DataProjectReader(ProjectReader):
    def __init__(self, local_datasource: ProjectDataSource):
        self.local_datasource = local_datasource

    def schema_version(self) -> int:
        return self.local_datasource.schema_version()

    def list_tables(self) -> list[str]:
        return self.local_datasource.list_tables()

    def table_columns(self, table: str) -> list[TableColumn]:
        return self.local_datasource.table_columns(table)

    def read_rows(self, table: str) -> TableRows:
        return self.local_datasource.read_rows(table)

    def recording_talkers(self) -> TableRows:
        return self.local_datasource.recording_talkers()

    def tiers(self) -> TableRows:
        return self.local_datasource.tiers()

    def labels(
        self,
        tiers: list[str] | None = None,
        recordings: list[str] | None = None,
        talkers: list[str] | None = None,
    ) -> TableRows:
        return self.local_datasource.labels(tiers, recordings, talkers)

    def close(self) -> None:
        self.local_datasource.database.close()

import os
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import Connection, Engine, create_engine, insert, inspect, select
from sqlalchemy.orm import Session

from core.project.constants import PROJECT_DATABASE_FILENAME
from data.base.base_entity import ON_DEMAND, BaseEntity
from data.base.columns import add_columns_if_missing
from data.base.schema_info import SCHEMA_VERSION, SchemaInfoEntity

# how long (seconds) a write waits for a database another program is writing to
LOCK_TIMEOUT = 5.0

# The table recordings were kept in before the database kept more than annotations
OLD_RECORDING_TABLE = "annotation"


class Database:
    engine: Engine

    def open_session(self) -> Session:
        return Session(self.engine)

    def schema_version(self) -> int:
        """The version of the schema the database was made with"""
        with self.engine.connect() as connection:
            return stored_version(connection) or SCHEMA_VERSION

    def reset(self) -> str | None:
        """Replace the database with a new empty one, returning the path of the
        backup of the old one"""
        raise NotImplementedError

    def close(self) -> None:
        """Release the connections to the database"""
        raise NotImplementedError


class SQLiteDatabase(Database):
    def connect(self, dir_path: str, read_only: bool = False):
        """Connect to the database of a project directory. A database that is
        written to is made, or brought up to date, first. One opened `read_only`
        is left as it is, and can be read while the app has the project open."""
        self.dir_path = dir_path
        file = Path(dir_path) / PROJECT_DATABASE_FILENAME
        url = (
            f"sqlite:///file:{file.resolve()}?mode=ro&uri=true"
            if read_only
            else f"sqlite:///{file}"
        )
        self.engine = create_engine(
            url,
            # Logging every statement slows large imports down a great deal, so it is
            # only done when asked for (to see what the app does: PHONLAB_SQL_ECHO=1)
            echo=os.environ.get("PHONLAB_SQL_ECHO") == "1",
            connect_args={"timeout": LOCK_TIMEOUT},
        )
        if not read_only:
            with self.engine.begin() as connection:
                prepare(connection)

    def close(self):
        """Close every connection to the database file. The engine reconnects if it is
        used again"""
        self.engine.dispose()

    def reset(self) -> str | None:
        """Move the database file aside as a timestamped backup and start a new one.
        Anything holding this object keeps working, as it is reconnected in place"""
        self.engine.dispose()

        backup = None
        database_file = Path(self.dir_path) / PROJECT_DATABASE_FILENAME
        if database_file.exists():
            stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
            backup_file = database_file.with_name(
                f"{database_file.stem}.{stamp}.db.bak"
            )
            suffix = 1
            while backup_file.exists():  # never overwrite an earlier backup
                backup_file = database_file.with_name(
                    f"{database_file.stem}.{stamp}-{suffix}.db.bak"
                )
                suffix += 1
            database_file.replace(backup_file)
            backup = str(backup_file)

        self.connect(self.dir_path)
        return backup


def prepare(connection: Connection) -> None:
    """Make the database what the entities say it is: an older database is brought
    up to date (its table of recordings renamed, the columns it lacks added) and the
    tables it lacks are made, except those made when first needed. A database with no
    schema version is marked with the current one."""
    names = inspect(connection).get_table_names()
    recording_table = "recording"
    if OLD_RECORDING_TABLE in names and recording_table not in names:
        preparer = connection.dialect.identifier_preparer
        connection.exec_driver_sql(
            f"ALTER TABLE {preparer.quote(OLD_RECORDING_TABLE)} "
            f"RENAME TO {preparer.quote(recording_table)}"
        )
        names = inspect(connection).get_table_names()

    for table in BaseEntity.metadata.sorted_tables:
        if table.name in names:
            add_columns_if_missing(
                connection,
                table.name,
                [c for c in table.columns if c.nullable and not c.primary_key],
            )
    BaseEntity.metadata.create_all(
        connection,
        tables=[
            table
            for table in BaseEntity.metadata.sorted_tables
            if not table.info.get(ON_DEMAND)
        ],
    )
    if stored_version(connection) == 0:
        connection.execute(insert(SchemaInfoEntity).values(version=SCHEMA_VERSION))


def stored_version(connection: Connection) -> int:
    """The schema version the database has stored: 0 if it has none"""
    if not inspect(connection).has_table(SchemaInfoEntity.__tablename__):
        return 0
    return connection.scalar(select(SchemaInfoEntity.version)) or 0

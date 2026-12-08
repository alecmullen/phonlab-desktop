import csv
import io
from pathlib import Path

import pandas as pd

from core.base.use_case_sync import UseCaseSync
from core.import_metadata.entity.metadata_table import MetadataTable
from core.project.entity.project_error import ProjectError

DELIMITERS = ",;\t|"
# a table of information as a script gives it: a DataFrame, or a CSV file
Table = pd.DataFrame | str | Path
SNIFF_BYTES = 8192


def read_metadata_csv(path: str) -> MetadataTable:
    """Reads a CSV file (comma, semicolon, tab or bar delimited, with or without a
    byte-order mark) whose first row names the columns.

    Raises ValueError if the file has no rows."""
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    try:
        dialect = csv.Sniffer().sniff(text[:SNIFF_BYTES], delimiters=DELIMITERS)
    except csv.Error:
        dialect = csv.excel

    rows = [
        [cell.strip() for cell in row]
        for row in csv.reader(io.StringIO(text), dialect)
        if any(cell.strip() for cell in row)
    ]
    if len(rows) < 2:
        raise ValueError("The file needs a row of column names and at least one row")

    width = len(rows[0])
    headers = _unique_headers(rows[0])
    body = [(row + [""] * width)[:width] for row in rows[1:]]
    return MetadataTable(headers, body)


def _unique_headers(raw: list[str]) -> list[str]:
    headers: list[str] = []
    for index, header in enumerate(raw, start=1):
        name = header or f"column {index}"
        unique, number = name, 1
        while unique in headers:
            number += 1
            unique = f"{name} ({number})"
        headers.append(unique)
    return headers


class ReadMetadataCsv(UseCaseSync[MetadataTable]):
    """Reads a CSV file whose first row names the columns (see `read_metadata_csv`).
    Raises ValueError if the file has no rows."""

    def __call__(self, path: str) -> MetadataTable:
        return read_metadata_csv(path)


def read_table(table: Table) -> MetadataTable:
    """A DataFrame, or a CSV file, as rows of text, as a CSV file is read. Raises
    ProjectError if the file cannot be read"""
    if isinstance(table, pd.DataFrame):
        frame = table.convert_dtypes()  # whole numbers stay whole
        return MetadataTable(
            [str(header) for header in frame.columns],
            [
                ["" if pd.isna(cell) else str(cell).strip() for cell in row]
                for row in frame.itertuples(index=False, name=None)
            ],
        )
    try:
        return read_metadata_csv(str(table))
    except (OSError, ValueError) as error:
        raise ProjectError(f"Cannot read {table} as a table: {error}") from error


def key_column(table: MetadataTable, key: str | None) -> str:
    """The column of `table` named `key`, the first by default. Raises ProjectError if
    it has no such column"""
    if not table.headers:
        raise ProjectError("The table has no columns")
    if key is None:
        return table.headers[0]
    if key not in table.headers:
        raise ProjectError(f"The table has no column {key!r}; it has {table.headers}")
    return key


def wanted_columns(
    table: MetadataTable, key: str, wanted: list[str] | None
) -> list[str]:
    """The headers of the columns to add: all but the key, or those `wanted`"""
    if wanted is not None and (
        unknown := [h for h in wanted if h not in table.headers]
    ):
        raise ProjectError(f"The table has no column {unknown}; it has {table.headers}")
    return [
        header
        for header in table.headers
        if header != key and (wanted is None or header in wanted)
    ]

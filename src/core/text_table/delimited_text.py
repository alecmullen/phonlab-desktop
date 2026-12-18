import csv
import math
from pathlib import Path

import soundfile as sf

from core.project.constants import TABLE_MAX_HEADER_LINES

WHITESPACE = " "  # as a delimiter: any run of spaces


def read_lines(path: str) -> list[str]:
    """The lines of a text file that have something in them"""
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    return [line for line in text.splitlines() if line.strip() != ""]


def audio_duration(audio_path: str | None) -> float | None:
    if audio_path is None:
        return None
    try:
        return float(sf.info(audio_path).duration)
    except (RuntimeError, ValueError):
        return None


def number(text: str) -> float | None:
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def detect_delimiter(lines: list[str]) -> str:
    for delimiter in ("\t", ","):
        if sum(delimiter in line for line in lines) >= len(lines) / 2:
            return delimiter
    return WHITESPACE


def split_row(line: str, delimiter: str, n_columns: int | None = None) -> list[str]:
    """The fields of a line. With WHITESPACE and `n_columns`, the last field is the rest
    of the line"""
    if delimiter == WHITESPACE:
        fields = line.split(None, n_columns - 1) if n_columns else line.split()
    elif delimiter == ",":
        fields = next(csv.reader([line]))
    else:
        fields = line.split(delimiter)
    return [field.strip() for field in fields]


def guess_skip(lines: list[str], delimiter: str) -> int:
    """How many lines come before the data: the fewest after which every line has
    at least two fields and some column is all numbers"""
    for skip in range(min(len(lines), TABLE_MAX_HEADER_LINES + 1)):
        rows = [split_row(line, delimiter) for line in lines[skip:]]
        if not rows or min(len(row) for row in rows) < 2:
            continue
        width = min(len(row) for row in rows)
        if any(all(number(row[c]) is not None for row in rows) for c in range(width)):
            return skip
    return 0


def guess_n_columns(lines: list[str], delimiter: str) -> int:
    """How many columns a table has. With WHITESPACE, when the same number of numbers
    begins every line and more than one word follows on some line, they are one
    column: the label."""
    rows = [split_row(line, delimiter) for line in lines]
    if delimiter == WHITESPACE:
        prefixes = {_numeric_prefix(row) for row in rows}
        if len(prefixes) == 1:
            (prefix,) = prefixes
            if prefix >= 1 and any(len(row) > prefix + 1 for row in rows):
                return prefix + 1
    widths = [len(row) for row in rows]
    return max(set(widths), key=widths.count)


def _numeric_prefix(row: list[str]) -> int:
    count = 0
    for field in row:
        if number(field) is None:
            break
        count += 1
    return count

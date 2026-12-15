
"""Strict CSV loading without silently dropping malformed rows or columns."""

import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LoadedCSV:
    """In-memory CSV content after structural validation."""

    path: Path
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]


def load_csv(path: Path) -> LoadedCSV:
    """Load a UTF-8 CSV and reject empty files or inconsistent records."""

    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Dataset file does not exist: {path}")

    if not path.is_file():
        raise IsADirectoryError(f"Dataset path is not a file: {path}")

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle, strict=True)

            try:
                raw_headers = next(reader)
            except StopIteration as exc:
                raise ValueError(
                    "CSV file is empty; a header row is required"
                ) from exc

            if not raw_headers:
                raise ValueError("CSV header row is empty")

            if any(not header.strip() for header in raw_headers):
                raise ValueError("CSV contains a blank column name")

            if len(set(raw_headers)) != len(raw_headers):
                raise ValueError("CSV contains duplicate column names")

            rows: list[tuple[str, ...]] = []

            for row_number, row in enumerate(reader, start=2):
                if len(row) != len(raw_headers):
                    raise ValueError(
                        f"CSV row {row_number} has {len(row)} fields; "
                        f"expected {len(raw_headers)}"
                    )

                rows.append(tuple(row))

    except UnicodeDecodeError as exc:
        raise ValueError("CSV must be encoded as UTF-8") from exc

    except csv.Error as exc:
        raise ValueError(f"Malformed CSV content: {exc}") from exc

    except OSError as exc:
        raise OSError(
            f"Unable to read dataset file {path}: {exc}"
        ) from exc

    return LoadedCSV(
        path=path,
        headers=tuple(raw_headers),
        rows=tuple(rows),
    )

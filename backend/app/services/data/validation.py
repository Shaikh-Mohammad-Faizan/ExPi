
"""Validation utilities for loaded datasets."""

from app.services.data.loader import LoadedCSV


def validate_loaded_csv(data: LoadedCSV) -> None:
    """Validate the basic structure and content of a loaded CSV."""

    if not data.headers:
        raise ValueError("Dataset must contain at least one column.")

    if not data.rows:
        raise ValueError("Dataset must contain at least one data row.")

    if len(set(data.headers)) != len(data.headers):
        raise ValueError("Dataset contains duplicate column names.")

    if any(not header.strip() for header in data.headers):
        raise ValueError("Dataset contains a blank column name.")

    for row_number, row in enumerate(data.rows, start=2):
        if len(row) != len(data.headers):
            raise ValueError(
                f"Row {row_number} has an inconsistent number of fields."
            )

    if all(not any(value.strip() for value in row) for row in data.rows):
        raise ValueError("Dataset contains no usable values.")

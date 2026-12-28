
"""Generate structured statistical profiles for uploaded CSV datasets."""

from pathlib import Path

from app.contracts.datasets import DatasetColumnProfile, DatasetProfile
from app.services.data.loader import load_csv
from app.services.data.validation import validate_loaded_csv


def _infer_data_type(values: list[str]) -> str:
    """Infer a basic data type from non-missing string values."""

    if not values:
        return "unknown"

    try:
        for value in values:
            int(value.strip())
        return "integer"
    except ValueError:
        pass

    try:
        for value in values:
            float(value.strip())
        return "numeric"
    except ValueError:
        pass

    return "string"


def profile_dataset(dataset_path: Path) -> DatasetProfile:
    """Profile a CSV dataset and return structured column statistics."""

    dataset_path = Path(dataset_path)

    data = load_csv(dataset_path)
    validate_loaded_csv(data)

    row_count = len(data.rows)
    column_count = len(data.headers)

    duplicate_row_count = row_count - len(set(data.rows))

    columns: list[DatasetColumnProfile] = []
    warnings: list[str] = []

    for column_index, column_name in enumerate(data.headers):
        values = [
            row[column_index].strip()
            for row in data.rows
        ]

        non_missing_values = [
            value for value in values if value != ""
        ]

        missing_count = len(values) - len(non_missing_values)
        unique_count = len(set(non_missing_values))

        data_type = _infer_data_type(non_missing_values)

        columns.append(
            DatasetColumnProfile(
                name=column_name,
                data_type=data_type,
                missing_count=missing_count,
                unique_count=unique_count,
            )
        )

        if missing_count > 0:
            warnings.append(
                f"Column '{column_name}' contains "
                f"{missing_count} missing values."
            )

        if unique_count <= 1:
            warnings.append(
                f"Column '{column_name}' has "
                "one or fewer unique non-missing values."
            )

    if duplicate_row_count > 0:
        warnings.append(
            f"Dataset contains {duplicate_row_count} duplicate rows."
        )

    if row_count < 10:
        warnings.append(
            "Dataset contains fewer than 10 rows; "
            "model evaluation may be unreliable."
        )

    return DatasetProfile(
        dataset_id=dataset_path.parent.name,
        filename=dataset_path.name,
        row_count=row_count,
        column_count=column_count,
        duplicate_row_count=duplicate_row_count,
        columns=columns,
        warnings=warnings,
    )


"""Heuristic checks for potential data leakage."""

from app.contracts.datasets import DatasetProfile


IDENTIFIER_NAMES = {
    "id",
    "uuid",
    "identifier",
    "record_id",
    "user_id",
    "customer_id",
}


def detect_potential_leakage(
    profile: DatasetProfile,
    target_column: str,
) -> list[str]:
    """Return warnings for columns that may introduce data leakage."""

    if target_column not in {column.name for column in profile.columns}:
        raise ValueError(
            f"Target column '{target_column}' does not exist in the dataset."
        )

    warnings: list[str] = []
    normalized_target = target_column.strip().lower()

    for column in profile.columns:
        normalized_name = column.name.strip().lower()

        if normalized_name == normalized_target:
            continue

        if normalized_target and normalized_target in normalized_name:
            warnings.append(
                f"Column '{column.name}' has a name related to the "
                f"target column '{target_column}'. Review it for leakage."
            )

        is_identifier = (
            normalized_name in IDENTIFIER_NAMES
            or normalized_name.endswith("_id")
            or normalized_name.endswith("_uuid")
        )

        if (
            is_identifier
            and profile.row_count > 0
            and column.unique_count >= profile.row_count * 0.9
        ):
            warnings.append(
                f"Column '{column.name}' appears to be a high-cardinality "
                "identifier. Review it before model training."
            )

    return warnings

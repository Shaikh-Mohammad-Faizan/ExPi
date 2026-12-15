
"""Unified validation for proposed ML experiment plans."""

from app.contracts.datasets import DatasetProfile
from app.contracts.experiments import ExperimentPlan, PlanValidationResult
from app.services.protocol.leakage import detect_potential_leakage
from app.services.protocol.splitting import select_split_strategy
from app.services.protocol.validation import select_validation_method


ALLOWED_MODELS = {
    "dummy_baseline",
    "random_forest",
    "hist_gradient_boosting",
}


def validate_experiment_plan(
    plan: ExperimentPlan,
    profile: DatasetProfile,
) -> PlanValidationResult:
    """Validate an experiment plan against dataset and protocol rules."""

    errors: list[str] = []
    warnings: list[str] = []

    target = next(
        (column for column in profile.columns
         if column.name == plan.target_column),
        None,
    )

    if target is None:
        errors.append(
            f"Target column '{plan.target_column}' does not exist."
        )

    if profile.row_count < 2:
        errors.append("Dataset must contain at least two rows.")

    if plan.task_type not in {"classification", "regression"}:
        errors.append(f"Unsupported task type: {plan.task_type}")

    if plan.random_seed < 0:
        errors.append("Random seed must be zero or greater.")

    if plan.max_runs < 1:
        errors.append("Maximum runs must be at least 1.")

    if not plan.candidate_models:
        errors.append("At least one candidate model is required.")

    if len(plan.candidate_models) != len(set(plan.candidate_models)):
        errors.append("Candidate model list contains duplicates.")

    for model_id in plan.candidate_models:
        if model_id not in ALLOWED_MODELS:
            errors.append(f"Unsupported candidate model: {model_id}")

    if plan.task_type in {"classification", "regression"}:
        try:
            expected_split = select_split_strategy(plan.task_type)
            expected_validation = select_validation_method(plan.task_type)

            if plan.split_strategy != expected_split:
                errors.append(
                    f"Task '{plan.task_type}' requires split strategy "
                    f"'{expected_split}'."
                )

            if plan.validation_method != expected_validation:
                errors.append(
                    f"Task '{plan.task_type}' requires validation method "
                    f"'{expected_validation}'."
                )

        except ValueError as exc:
            errors.append(str(exc))

    if target is not None:
        if target.missing_count > 0:
            warnings.append(
                f"Target column '{target.name}' contains "
                f"{target.missing_count} missing values."
            )

        if target.unique_count < 2:
            errors.append(
                f"Target column '{target.name}' must contain "
                "at least two distinct non-missing values."
            )

        warnings.extend(
            detect_potential_leakage(profile, plan.target_column)
        )

    return PlanValidationResult(
        is_valid=len(errors) == 0,
        warnings=warnings,
        errors=errors,
    )

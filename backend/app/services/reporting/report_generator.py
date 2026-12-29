
"""Generate structured research reports from experiment runs."""

from app.contracts.reports import ExperimentReport
from app.contracts.runs import RunResult


LOWER_IS_BETTER = {"mae", "mse", "rmse", "log_loss"}
HIGHER_IS_BETTER = {"accuracy", "precision", "recall", "f1", "r2"}


def generate_experiment_report(
    experiment_id: str,
    runs: list[RunResult],
    primary_metric: str,
) -> ExperimentReport:
    """Generate a structured report from recorded experiment runs.

    The report describes measured results without making causal claims.
    """

    if not experiment_id.strip():
        raise ValueError("Experiment ID cannot be empty.")

    if not primary_metric.strip():
        raise ValueError("Primary metric cannot be empty.")

    if any(run.experiment_id != experiment_id for run in runs):
        raise ValueError(
            "All runs must belong to the requested experiment."
        )

    completed_runs = [
        run for run in runs if run.status == "completed"
    ]

    failed_runs = [
        run for run in runs if run.status != "completed"
    ]

    measured_results: list[dict[str, object]] = []

    for run in runs:
        measured_results.append({
            "run_id": run.run_id,
            "model_id": run.model_id,
            "status": run.status,
            "metrics": run.metrics,
            "parameters": run.parameters,
            "error_message": run.error_message,
        })

    warnings: list[str] = []
    limitations: list[str] = []

    if failed_runs:
        warnings.append(
            f"{len(failed_runs)} of {len(runs)} model runs failed."
        )

    if not completed_runs:
        summary = "No model runs completed successfully."
        interpretation = (
            "The experiment produced no successful model results. "
            "Investigate execution errors before drawing conclusions."
        )
        limitations.append(
            "No successful model metrics are available for comparison."
        )
        hypotheses = [
            "Investigate the failed model runs and resolve their errors.",
            "Review the dataset and experiment configuration before retrying.",
        ]

        return ExperimentReport(
            experiment_id=experiment_id,
            summary=summary,
            measured_results=measured_results,
            warnings=warnings,
            limitations=limitations,
            interpretation=interpretation,
            next_experiment_hypotheses=hypotheses,
        )

    comparable_runs = [
        run for run in completed_runs
        if primary_metric in run.metrics
    ]

    if not comparable_runs:
        warnings.append(
            f"No completed run contains the primary metric "
            f"'{primary_metric}'."
        )

        summary = (
            f"{len(completed_runs)} model runs completed, "
            "but no comparable primary metric was recorded."
        )
        interpretation = (
            "The available results cannot be ranked using the "
            "requested primary metric."
        )
        limitations.append(
            "Primary metric values are unavailable for comparison."
        )
        hypotheses = [
            "Review metric calculation and run configuration.",
            "Repeat the experiment after ensuring the primary metric is recorded.",
        ]

    else:
        if primary_metric in LOWER_IS_BETTER:
            best_run = min(
                comparable_runs,
                key=lambda run: run.metrics[primary_metric],
            )
            direction = "lowest"
        elif primary_metric in HIGHER_IS_BETTER:
            best_run = max(
                comparable_runs,
                key=lambda run: run.metrics[primary_metric],
            )
            direction = "highest"
        else:
            raise ValueError(
                f"Unsupported primary metric: {primary_metric}"
            )

        best_value = best_run.metrics[primary_metric]

        summary = (
            f"{len(completed_runs)} model runs completed successfully. "
            f"{best_run.model_id} achieved the {direction} "
            f"{primary_metric} value: {best_value:.4f}."
        )

        interpretation = (
            f"Among the completed runs with an available "
            f"{primary_metric} value, {best_run.model_id} "
            f"performed best on the selected metric. "
            "This comparison does not establish statistical "
            "significance or generalization beyond the evaluated data."
        )

        hypotheses = [
            f"Evaluate whether {best_run.model_id} performs consistently "
            "across additional random seeds.",
            "Compare model performance using an appropriate "
            "cross-validation protocol.",
            "Inspect feature importance and error patterns before "
            "proposing further model changes.",
        ]

    limitations.append(
        "Results are based on five-fold stratified cross-validation. Reported metrics are the mean across the five folds, with standard deviations provided to describe fold-to-fold variation."
    )
    limitations.append(
        "Metric comparisons alone do not establish statistical significance."
    )
    limitations.append(
        "Automated report interpretation is descriptive, not causal."
    )

    return ExperimentReport(
        experiment_id=experiment_id,
        summary=summary,
        measured_results=measured_results,
        warnings=warnings,
        limitations=limitations,
        interpretation=interpretation,
        next_experiment_hypotheses=hypotheses,
    )

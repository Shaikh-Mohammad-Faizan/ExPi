
"""Central registry of supported machine-learning models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelSpec:
    """Metadata describing a supported ML model."""

    model_id: str
    display_name: str
    supported_tasks: frozenset[str]


MODEL_REGISTRY: dict[str, ModelSpec] = {
    "dummy_baseline": ModelSpec(
        model_id="dummy_baseline",
        display_name="Dummy Baseline",
        supported_tasks=frozenset({"classification", "regression"}),
    ),
    "random_forest": ModelSpec(
        model_id="random_forest",
        display_name="Random Forest",
        supported_tasks=frozenset({"classification", "regression"}),
    ),
    "hist_gradient_boosting": ModelSpec(
        model_id="hist_gradient_boosting",
        display_name="Histogram Gradient Boosting",
        supported_tasks=frozenset({"classification", "regression"}),
    ),
}


def get_model_spec(model_id: str) -> ModelSpec:
    """Retrieve a registered model by its ID."""

    if model_id not in MODEL_REGISTRY:
        raise ValueError(f"Unsupported model ID: {model_id}")

    return MODEL_REGISTRY[model_id]


def get_available_models(
    task_type: str | None = None,
) -> tuple[ModelSpec, ...]:
    """Return all registered models, optionally filtered by task type."""

    if task_type is not None and task_type not in {
        "classification",
        "regression",
    }:
        raise ValueError(f"Unsupported task type: {task_type}")

    models = tuple(MODEL_REGISTRY.values())

    if task_type is None:
        return models

    return tuple(
        model
        for model in models
        if task_type in model.supported_tasks
    )

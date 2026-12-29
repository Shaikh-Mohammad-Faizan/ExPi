
"""Construction of complete preprocessing and ML model pipelines."""

from sklearn.pipeline import Pipeline

from app.services.ml.factory import create_model
from app.services.ml.preprocessing import build_preprocessor


def build_ml_pipeline(
    model_id: str,
    task_type: str,
    feature_data,
    random_seed: int = 42,
) -> Pipeline:
    """Build a complete preprocessing and estimator pipeline."""

    preprocessor = build_preprocessor(feature_data)

    model = create_model(
        model_id=model_id,
        task_type=task_type,
        random_seed=random_seed,
    )

    return Pipeline(
        steps=[
            ("preprocessing", preprocessor),
            ("model", model),
        ]
    )

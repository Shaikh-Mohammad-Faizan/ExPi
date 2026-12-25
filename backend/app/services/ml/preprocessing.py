
"""Leakage-safe preprocessing for numerical and categorical features."""

import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


def build_preprocessor(feature_data: pd.DataFrame) -> ColumnTransformer:
    """Build a preprocessing transformer based on feature column types.

    Numerical columns receive median imputation.
    Categorical columns receive constant imputation and one-hot encoding.

    The returned transformer must be fitted only on training data.
    """

    if not isinstance(feature_data, pd.DataFrame):
        raise TypeError("Feature data must be a pandas DataFrame.")

    if feature_data.empty:
        raise ValueError("Feature data must contain rows and columns.")

    if feature_data.columns.duplicated().any():
        raise ValueError("Feature data contains duplicate column names.")

    numeric_columns = feature_data.select_dtypes(
        include=["number"]
    ).columns.tolist()

    categorical_columns = feature_data.select_dtypes(
        exclude=["number"]
    ).columns.tolist()

    transformers = []

    if numeric_columns:
        numeric_pipeline = Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(
                        strategy="median",
                        keep_empty_features=True,
                    ),
                ),
            ]
        )

        transformers.append(
            ("numeric", numeric_pipeline, numeric_columns)
        )

    if categorical_columns:
        categorical_pipeline = Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(
                        strategy="constant",
                        fill_value="__missing__",
                        keep_empty_features=True,
                    ),
                ),
                (
                    "encoder",
                    OneHotEncoder(handle_unknown="ignore"),
                ),
            ]
        )

        transformers.append(
            ("categorical", categorical_pipeline, categorical_columns)
        )

    return ColumnTransformer(
        transformers=transformers,
        remainder="drop",
    )

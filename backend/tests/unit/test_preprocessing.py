
"""Unit tests for ML preprocessing."""

import unittest

import pandas as pd

from sklearn.compose import ColumnTransformer

from app.services.ml.preprocessing import build_preprocessor


class TestPreprocessing(unittest.TestCase):

    def test_builds_preprocessor_for_mixed_columns(self):
        data = pd.DataFrame({
            "age": [20, 25, 30],
            "salary": [30000, 40000, 50000],
            "city": ["Mumbai", "Pune", "Delhi"],
        })

        preprocessor = build_preprocessor(data)

        self.assertIsInstance(preprocessor, ColumnTransformer)

    def test_handles_missing_numerical_values(self):
        data = pd.DataFrame({
            "age": [20, None, 30],
            "salary": [30000, 40000, None],
        })

        preprocessor = build_preprocessor(data)
        transformed = preprocessor.fit_transform(data)

        self.assertEqual(transformed.shape[0], 3)
        self.assertFalse(pd.isna(transformed).any())

    def test_handles_missing_categorical_values(self):
        data = pd.DataFrame({
            "city": ["Mumbai", None, "Delhi"],
            "department": ["IT", "HR", "IT"],
        })

        preprocessor = build_preprocessor(data)
        transformed = preprocessor.fit_transform(data)

        self.assertEqual(transformed.shape[0], 3)
        self.assertGreater(transformed.shape[1], 0)

    def test_handles_unknown_categories(self):
        training_data = pd.DataFrame({
            "city": ["Mumbai", "Pune", "Delhi"],
        })

        new_data = pd.DataFrame({
            "city": ["Mumbai", "Bangalore"],
        })

        preprocessor = build_preprocessor(training_data)
        preprocessor.fit(training_data)

        transformed = preprocessor.transform(new_data)

        self.assertEqual(transformed.shape[0], 2)

    def test_rejects_empty_dataframe(self):
        data = pd.DataFrame()

        with self.assertRaises(ValueError):
            build_preprocessor(data)

    def test_rejects_duplicate_column_names(self):
        data = pd.DataFrame(
            [[20, 30000]],
            columns=["age", "age"],
        )

        with self.assertRaises(ValueError):
            build_preprocessor(data)

    def test_rejects_non_dataframe_input(self):
        with self.assertRaises(TypeError):
            build_preprocessor([[20, 30000]])


if __name__ == "__main__":
    unittest.main()

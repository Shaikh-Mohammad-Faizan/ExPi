
"""Unit tests for potential data leakage detection."""

import unittest

from app.contracts.datasets import DatasetColumnProfile, DatasetProfile
from app.services.protocol.leakage import detect_potential_leakage


class TestLeakageDetection(unittest.TestCase):

    def setUp(self):
        self.profile = DatasetProfile(
            dataset_id="test_dataset",
            filename="sample.csv",
            row_count=100,
            column_count=4,
            duplicate_row_count=0,
            columns=[
                DatasetColumnProfile(
                    name="customer_id",
                    data_type="integer",
                    missing_count=0,
                    unique_count=100,
                ),
                DatasetColumnProfile(
                    name="income",
                    data_type="numeric",
                    missing_count=0,
                    unique_count=80,
                ),
                DatasetColumnProfile(
                    name="predicted_income",
                    data_type="numeric",
                    missing_count=0,
                    unique_count=75,
                ),
                DatasetColumnProfile(
                    name="age",
                    data_type="integer",
                    missing_count=0,
                    unique_count=50,
                ),
            ],
            warnings=[],
        )

    def test_detects_target_related_column(self):
        warnings = detect_potential_leakage(
            self.profile,
            "income",
        )

        self.assertTrue(
            any("predicted_income" in warning for warning in warnings)
        )

    def test_detects_high_cardinality_identifier(self):
        warnings = detect_potential_leakage(
            self.profile,
            "income",
        )

        self.assertTrue(
            any("customer_id" in warning for warning in warnings)
        )

    def test_does_not_flag_ordinary_column(self):
        warnings = detect_potential_leakage(
            self.profile,
            "income",
        )

        self.assertFalse(
            any("'age'" in warning for warning in warnings)
        )

    def test_rejects_missing_target_column(self):
        with self.assertRaises(ValueError):
            detect_potential_leakage(
                self.profile,
                "missing_target",
            )


if __name__ == "__main__":
    unittest.main()

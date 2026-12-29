
"""Unit tests for cross-validation method selection."""

import unittest

from app.services.protocol.validation import (
    CLASSIFICATION_VALIDATION,
    REGRESSION_VALIDATION,
    select_validation_method,
)


class TestValidationMethod(unittest.TestCase):

    def test_classification_uses_stratified_k_fold(self):
        result = select_validation_method("classification")
        self.assertEqual(result, CLASSIFICATION_VALIDATION)

    def test_regression_uses_k_fold(self):
        result = select_validation_method("regression")
        self.assertEqual(result, REGRESSION_VALIDATION)

    def test_unsupported_task_type_is_rejected(self):
        with self.assertRaises(ValueError):
            select_validation_method("clustering")


if __name__ == "__main__":
    unittest.main()

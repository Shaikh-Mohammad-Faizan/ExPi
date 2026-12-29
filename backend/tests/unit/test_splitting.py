
"""Unit tests for experiment data-splitting strategies."""

import unittest

from app.services.protocol.splitting import (
    CLASSIFICATION_SPLIT,
    REGRESSION_SPLIT,
    select_split_strategy,
)


class TestSplittingStrategy(unittest.TestCase):

    def test_classification_uses_stratified_split(self):
        result = select_split_strategy("classification")
        self.assertEqual(result, CLASSIFICATION_SPLIT)

    def test_regression_uses_random_split(self):
        result = select_split_strategy("regression")
        self.assertEqual(result, REGRESSION_SPLIT)

    def test_unsupported_task_type_is_rejected(self):
        with self.assertRaises(ValueError):
            select_split_strategy("clustering")


if __name__ == "__main__":
    unittest.main()

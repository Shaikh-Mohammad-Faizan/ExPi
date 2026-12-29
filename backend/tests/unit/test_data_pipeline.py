
"""Unit tests for the CSV loading, validation, and profiling pipeline."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.services.data.loader import load_csv
from app.services.data.profiler import profile_dataset
from app.services.data.validation import validate_loaded_csv


class TestDataPipeline(unittest.TestCase):

    def test_load_csv_reads_headers_and_rows(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            path.write_text(
                "name,age\nFaizan,20\nMahi,21\n",
                encoding="utf-8",
            )

            data = load_csv(path)

            self.assertEqual(data.headers, ("name", "age"))
            self.assertEqual(len(data.rows), 2)

    def test_load_csv_rejects_inconsistent_rows(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.csv"
            path.write_text(
                "name,age\nFaizan,20\nMahi\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "expected 2"):
                load_csv(path)

    def test_validation_rejects_empty_dataset(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "empty.csv"
            path.write_text("name,age\n", encoding="utf-8")

            data = load_csv(path)

            with self.assertRaisesRegex(
                ValueError,
                "at least one data row",
            ):
                validate_loaded_csv(data)

    def test_profile_dataset_generates_statistics(self):
        with TemporaryDirectory() as directory:
            dataset_dir = Path(directory) / "test_dataset"
            dataset_dir.mkdir()

            path = dataset_dir / "sample.csv"
            path.write_text(
                "name,age\n"
                "Faizan,20\n"
                "Mahi,21\n"
                "Faizan,20\n"
                "Ali,\n",
                encoding="utf-8",
            )

            profile = profile_dataset(path)

            self.assertEqual(profile.dataset_id, "test_dataset")
            self.assertEqual(profile.filename, "sample.csv")
            self.assertEqual(profile.row_count, 4)
            self.assertEqual(profile.column_count, 2)
            self.assertEqual(profile.duplicate_row_count, 1)

            self.assertEqual(profile.columns[0].data_type, "string")
            self.assertEqual(profile.columns[1].data_type, "integer")
            self.assertEqual(profile.columns[1].missing_count, 1)


if __name__ == "__main__":
    unittest.main()

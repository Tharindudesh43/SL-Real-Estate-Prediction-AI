import csv
import json
import tempfile
import unittest
from pathlib import Path

from pipeline.validate_synthetic_dataset import (
    REQUIRED_COLUMNS,
    prepare_synthetic_dataset,
)


class SyntheticDatasetValidationTests(unittest.TestCase):
    def _write_inputs(self, directory, rows, data_type="synthetic"):
        directory = Path(directory)
        input_csv = directory / "input.csv"
        manifest = directory / "manifest.json"
        with input_csv.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=REQUIRED_COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        manifest.write_text(
            json.dumps(
                {
                    "data_type": data_type,
                    "license": "MIT",
                    "source_url": "https://example.test/synthetic",
                }
            ),
            encoding="utf-8",
        )
        return input_csv, manifest

    @staticmethod
    def _row(area, district, bathrooms="2"):
        return {
            "district": district,
            "area": area,
            "perch": "10",
            "bedrooms": "3",
            "bathrooms": bathrooms,
            "kitchen_area_sqft": "90",
            "parking_spots": "1",
            "has_garden": "TRUE",
            "has_ac": "FALSE",
            "water_supply": "Pipe-borne",
            "electricity": "Single phase",
            "floors": "2",
            "year_built": "2010",
            "price_lkr": "50000000",
        }

    def test_writes_synthetic_tag_and_quality_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            input_csv, manifest = self._write_inputs(
                directory,
                [
                    self._row("Wattala", "Gampaha"),
                    self._row("Rajagiriya", "Colombo"),
                ],
            )
            output_csv = Path(directory) / "output.csv"
            report_json = Path(directory) / "report.json"

            report = prepare_synthetic_dataset(
                input_csv, manifest, output_csv, report_json
            )

            self.assertEqual(report["row_count"], 2)
            self.assertEqual(report["wattala_rows_by_district"], {"Gampaha": 1})
            self.assertFalse(report["real_market_training_eligible"])
            with output_csv.open(encoding="utf-8", newline="") as file:
                output_reader = csv.DictReader(file)
                self.assertEqual(
                    output_reader.fieldnames,
                    list(REQUIRED_COLUMNS) + ["data_origin"],
                )
                output_rows = list(output_reader)
            self.assertEqual(
                [row["data_origin"] for row in output_rows],
                ["synthetic", "synthetic"],
            )
            self.assertEqual(
                json.loads(report_json.read_text(encoding="utf-8"))["data_origin"],
                "synthetic",
            )

    def test_rejects_manifest_not_marked_synthetic(self):
        with tempfile.TemporaryDirectory() as directory:
            input_csv, manifest = self._write_inputs(
                directory, [self._row("Wattala", "Gampaha")], data_type="real"
            )

            with self.assertRaisesRegex(ValueError, "must identify.*synthetic"):
                prepare_synthetic_dataset(
                    input_csv,
                    manifest,
                    Path(directory) / "output.csv",
                    Path(directory) / "report.json",
                )

    def test_rejects_invalid_numeric_values(self):
        with tempfile.TemporaryDirectory() as directory:
            row = self._row("Wattala", "Gampaha")
            row["price_lkr"] = "not-a-price"
            input_csv, manifest = self._write_inputs(directory, [row])

            with self.assertRaisesRegex(ValueError, "Invalid price_lkr"):
                prepare_synthetic_dataset(
                    input_csv,
                    manifest,
                    Path(directory) / "output.csv",
                    Path(directory) / "report.json",
                )


if __name__ == "__main__":
    unittest.main()

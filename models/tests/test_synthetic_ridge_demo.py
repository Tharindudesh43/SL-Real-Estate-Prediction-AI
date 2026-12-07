import csv
import json
import tempfile
import unittest
from pathlib import Path

from models.synthetic_ridge_demo import train_and_evaluate


class SyntheticRidgeDemoTests(unittest.TestCase):
    def _write_inputs(self, directory, data_type="synthetic", origin="synthetic"):
        directory = Path(directory)
        csv_path = directory / "fixture.csv"
        manifest_path = directory / "manifest.json"
        fields = [
            "district",
            "area",
            "perch",
            "bedrooms",
            "bathrooms",
            "kitchen_area_sqft",
            "parking_spots",
            "has_garden",
            "has_ac",
            "water_supply",
            "electricity",
            "floors",
            "year_built",
            "price_lkr",
            "data_origin",
        ]
        rows = []
        for i in range(20):
            rows.append(
                {
                    "district": "Gampaha",
                    "area": "Wattala" if i % 2 else "Mabola",
                    "perch": 8 + i,
                    "bedrooms": 2 + i % 4,
                    "bathrooms": 1 + i % 3,
                    "kitchen_area_sqft": 80 + i * 2,
                    "parking_spots": i % 3,
                    "has_garden": "TRUE" if i % 2 else "FALSE",
                    "has_ac": "FALSE" if i % 2 else "TRUE",
                    "water_supply": "Pipe-borne",
                    "electricity": "Single phase",
                    "floors": 1 + i % 2,
                    "year_built": 2000 + i,
                    "price_lkr": 10_000_000 + i * 1_000_000,
                    "data_origin": origin,
                }
            )
        with csv_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        manifest_path.write_text(
            json.dumps(
                {
                    "data_type": data_type,
                    "source_url": "https://example.test/synthetic",
                    "license": "MIT",
                }
            ),
            encoding="utf-8",
        )
        return csv_path, manifest_path

    def test_trains_evaluates_and_labels_synthetic_only(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path, manifest_path = self._write_inputs(directory)

            result = train_and_evaluate(csv_path, manifest_path)

        self.assertEqual(result["data_origin"], "synthetic")
        self.assertFalse(result["real_market_training_or_validation"])
        self.assertEqual(result["train_rows"], 16)
        self.assertEqual(result["test_rows"], 4)
        self.assertIn("ridge_regression", result["test_metrics"])
        self.assertIn("mae_lkr", result["test_metrics"]["ridge_regression"])

    def test_rejects_non_synthetic_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path, manifest_path = self._write_inputs(directory, data_type="real")

            with self.assertRaisesRegex(ValueError, "requires a synthetic"):
                train_and_evaluate(csv_path, manifest_path)

    def test_rejects_rows_without_synthetic_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path, manifest_path = self._write_inputs(directory, origin="real")

            with self.assertRaisesRegex(ValueError, "data_origin=synthetic"):
                train_and_evaluate(csv_path, manifest_path)


if __name__ == "__main__":
    unittest.main()

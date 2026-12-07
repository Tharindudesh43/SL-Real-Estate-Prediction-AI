import csv
import json
import tempfile
import unittest
from pathlib import Path

from models.train_price_model import train_price_model


class StageCModelTests(unittest.TestCase):
    def _write_inputs(
        self,
        directory,
        data_type="synthetic",
        origin="synthetic",
        approved_for_training=False,
    ):
        directory = Path(directory)
        csv_path = directory / "fixture.csv"
        manifest_path = directory / "manifest.json"
        columns = [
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
        for i in range(40):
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
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        manifest_path.write_text(
            json.dumps(
                {
                    "data_type": data_type,
                    "source_url": "https://example.test/synthetic",
                    "license": "MIT",
                    "approved_for_training": approved_for_training,
                }
            ),
            encoding="utf-8",
        )
        return csv_path, manifest_path

    def test_requires_explicit_synthetic_demo(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path, manifest_path = self._write_inputs(directory)
            with self.assertRaisesRegex(ValueError, "requires --synthetic-demo"):
                train_price_model(
                    csv_path,
                    manifest_path,
                    Path(directory) / "output",
                )

    def test_trains_evaluates_and_writes_shap_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path, manifest_path = self._write_inputs(directory)
            output_dir = Path(directory) / "output"
            report = train_price_model(
                csv_path,
                manifest_path,
                output_dir,
                synthetic_demo=True,
                n_estimators=8,
                shap_sample_size=4,
            )

            self.assertEqual(report["stage"], "C - AI Models")
            self.assertEqual(report["data_origin"], "synthetic")
            self.assertFalse(report["real_market_training_or_validation"])
            self.assertIsNotNone(report["test_metrics"]["xgboost"]["r2"])
            for name in (
                "xgboost_price_model.joblib",
                "evaluation_metrics.json",
                "shap_feature_importance.csv",
                "shap_summary.png",
            ):
                self.assertTrue((output_dir / name).is_file(), name)

    def test_rejects_mixed_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path, manifest_path = self._write_inputs(
                directory, data_type="synthetic", origin="real"
            )
            with self.assertRaisesRegex(ValueError, "must both identify"):
                train_price_model(
                    csv_path,
                    manifest_path,
                    Path(directory) / "output",
                    synthetic_demo=True,
                )

    def test_requires_training_approval_for_real_data(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path, manifest_path = self._write_inputs(
                directory,
                data_type="real",
                origin="real",
                approved_for_training=False,
            )
            with self.assertRaisesRegex(ValueError, "approved_for_training=true"):
                train_price_model(
                    csv_path,
                    manifest_path,
                    Path(directory) / "output",
                )


if __name__ == "__main__":
    unittest.main()

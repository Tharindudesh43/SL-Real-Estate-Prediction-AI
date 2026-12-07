"""Train a clearly synthetic-only ridge-regression demonstration."""

import utils.transport
import utils.session
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


NUMERIC_FEATURES = (
    "perch",
    "bedrooms",
    "bathrooms",
    "kitchen_area_sqft",
    "parking_spots",
    "has_garden",
    "has_ac",
    "floors",
    "year_built",
)
CATEGORICAL_FEATURES = ("district", "area", "water_supply", "electricity")
TARGET_COLUMN = "price_lkr"
REQUIRED_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES + (TARGET_COLUMN, "data_origin")
TARGET_SCALE_LKR = 1_000_000.0


def _encoded_features(frame, category_levels):
    numeric = frame.loc[:, NUMERIC_FEATURES].copy()
    for column in ("has_garden", "has_ac"):
        numeric[column] = numeric[column].astype(str).str.upper().map(
            {"TRUE": 1.0, "FALSE": 0.0}
        )
    numeric = numeric.astype(float)

    categorical = pd.get_dummies(
        frame.loc[:, CATEGORICAL_FEATURES].astype(str),
        columns=list(CATEGORICAL_FEATURES),
        dtype=float,
    )
    categorical = categorical.reindex(columns=category_levels, fill_value=0.0)
    return pd.concat([numeric, categorical], axis=1)


def train_and_evaluate(csv_path, manifest_path, seed=42, test_fraction=0.2, alpha=1.0):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if manifest.get("data_type") != "synthetic":
        raise ValueError("Model demonstration requires a synthetic dataset manifest")

    frame = pd.read_csv(csv_path)
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(frame.columns))
    if missing_columns:
        raise ValueError("Dataset is missing required columns: {}".format(", ".join(missing_columns)))
    if frame.empty or not frame["data_origin"].eq("synthetic").all():
        raise ValueError("Every input row must be tagged data_origin=synthetic")
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction must be between 0 and 1")
    if alpha <= 0:
        raise ValueError("alpha must be positive")

    target = pd.to_numeric(frame[TARGET_COLUMN], errors="raise").to_numpy(dtype=float)
    if not np.isfinite(target).all() or (target <= 0).any():
        raise ValueError("Target prices must be finite positive values")

    row_indices = np.random.default_rng(seed).permutation(len(frame))
    test_count = max(1, int(round(len(frame) * test_fraction)))
    test_indices = row_indices[:test_count]
    train_indices = row_indices[test_count:]
    if not len(train_indices):
        raise ValueError("Dataset must contain at least two rows")

    train = frame.iloc[train_indices]
    test = frame.iloc[test_indices]
    category_levels = pd.get_dummies(
        train.loc[:, CATEGORICAL_FEATURES].astype(str),
        columns=list(CATEGORICAL_FEATURES),
        dtype=float,
    ).columns.tolist()
    train_matrix = _encoded_features(train, category_levels)
    test_matrix = _encoded_features(test, category_levels)

    means = train_matrix.loc[:, NUMERIC_FEATURES].mean()
    scales = train_matrix.loc[:, NUMERIC_FEATURES].std(ddof=0).replace(0, 1.0)
    train_matrix.loc[:, NUMERIC_FEATURES] = (
        train_matrix.loc[:, NUMERIC_FEATURES] - means
    ) / scales
    test_matrix.loc[:, NUMERIC_FEATURES] = (
        test_matrix.loc[:, NUMERIC_FEATURES] - means
    ) / scales

    feature_names = train_matrix.columns.tolist()
    x_train = train_matrix.to_numpy(dtype=float)
    x_test = test_matrix.to_numpy(dtype=float)
    x_train = np.column_stack((np.ones(len(x_train)), x_train))
    x_test = np.column_stack((np.ones(len(x_test)), x_test))
    y_train = target[train_indices] / TARGET_SCALE_LKR
    y_test = target[test_indices]

    penalty = np.eye(x_train.shape[1], dtype=float) * alpha
    penalty[0, 0] = 0.0
    coefficients = np.linalg.solve(
        x_train.T @ x_train + penalty,
        x_train.T @ y_train,
    )
    predictions = x_test @ coefficients * TARGET_SCALE_LKR

    mean_prediction = float(y_train.mean() * TARGET_SCALE_LKR)

    def metrics(actual, predicted):
        residuals = actual - predicted
        total_variance = np.sum((actual - np.mean(actual)) ** 2)
        return {
            "mae_lkr": float(np.mean(np.abs(residuals))),
            "rmse_lkr": float(np.sqrt(np.mean(residuals**2))),
            "r2": float(1.0 - np.sum(residuals**2) / total_variance)
            if total_variance
            else None,
        }

    return {
        "report_type": "synthetic_model_demonstration",
        "data_origin": "synthetic",
        "real_market_training_or_validation": False,
        "source_url": manifest.get("source_url", ""),
        "license": manifest.get("license", "unspecified"),
        "dataset_rows": int(len(frame)),
        "train_rows": int(len(train_indices)),
        "test_rows": int(len(test_indices)),
        "test_fraction": float(test_fraction),
        "random_seed": int(seed),
        "model": "Ridge regression (closed-form linear baseline)",
        "regularization_alpha": float(alpha),
        "target": TARGET_COLUMN,
        "features": list(NUMERIC_FEATURES + CATEGORICAL_FEATURES),
        "synthetic_field_semantics_note": (
            "kitchen_area_sqft is kept as a fixture field and is not claimed to "
            "represent verified built-up area."
        ),
        "test_metrics": {
            "ridge_regression": metrics(y_test, predictions),
            "training_mean_baseline": metrics(
                y_test,
                np.full(len(y_test), mean_prediction, dtype=float),
            ),
        },
        "model_parameters": {
            "intercept_price_millions_lkr": float(coefficients[0]),
            "target_scale_lkr": TARGET_SCALE_LKR,
            "numeric_means": {k: float(v) for k, v in means.items()},
            "numeric_scales": {k: float(v) for k, v in scales.items()},
            "categorical_dummy_columns": category_levels,
            "feature_names": feature_names,
            "coefficients": [float(value) for value in coefficients[1:]],
        },
        "limitations": [
            "The source data is synthetic, not verified market data.",
            "Test metrics describe only a random holdout from this synthetic fixture.",
            "The split does not establish geographic or temporal generalization.",
            "No real-listing price prediction or market-performance claim is supported.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(
        description="Run a synthetic-only real-estate price model demonstration."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=Path("data/processed/house_prices_srilanka_dev.csv"),
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("data/raw/house_prices_srilanka.manifest.json"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/synthetic_model_demonstration.json"),
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    result = train_and_evaluate(args.csv, args.manifest, seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    scores = result["test_metrics"]
    print(
        "Trained synthetic-only {} on {} rows; holdout {} rows; "
        "Ridge MAE: {:,.0f} LKR.".format(
            result["model"],
            result["train_rows"],
            result["test_rows"],
            scores["ridge_regression"]["mae_lkr"],
        )
    )
    print("Results are synthetic-only and are not real-market evidence.")


if __name__ == "__main__":
    main()

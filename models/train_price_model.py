"""Train and explain the Stage C property-price regression model."""

import argparse
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBRegressor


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
REQUIRED_COLUMNS = (
    NUMERIC_FEATURES
    + CATEGORICAL_FEATURES
    + (TARGET_COLUMN, "data_origin")
)


def _validate_provenance(frame, manifest, allow_synthetic):
    origin_values = frame["data_origin"]
    if origin_values.isna().any() or origin_values.astype(str).str.strip().eq("").any():
        raise ValueError("Every row must have a data_origin value")
    origins = set(origin_values.astype(str).str.casefold())
    dataset_type = str(manifest.get("data_type", "")).casefold()

    if origins == {"synthetic"} and dataset_type == "synthetic":
        if not allow_synthetic:
            raise ValueError(
                "Synthetic input requires --synthetic-demo; its results are not "
                "real-market evidence"
            )
        return "synthetic"
    if origins == {"real"} and dataset_type == "real":
        if manifest.get("approved_for_training") is not True:
            raise ValueError(
                "Real-data training requires approved_for_training=true in the manifest"
            )
        return "real"
    raise ValueError(
        "CSV data_origin and manifest data_type must both identify one "
        "consistent real or synthetic dataset"
    )


def _prepare_features(frame):
    features = frame.loc[:, NUMERIC_FEATURES + CATEGORICAL_FEATURES].copy()
    if features.isna().any().any():
        raise ValueError("Feature data contains missing values")
    for column in ("has_garden", "has_ac"):
        normalized = features[column].astype(str).str.casefold()
        mapped = normalized.map({"true": 1.0, "false": 0.0})
        if mapped.isna().any():
            raise ValueError("Invalid boolean values in {}".format(column))
        features[column] = mapped

    for column in NUMERIC_FEATURES:
        features[column] = pd.to_numeric(features[column], errors="raise")
    for column in CATEGORICAL_FEATURES:
        features[column] = features[column].astype(str)
        if features[column].str.strip().eq("").any():
            raise ValueError("Categorical feature {} contains blank values".format(column))
    return features


def _metrics(actual, predicted):
    return {
        "mae_lkr": float(mean_absolute_error(actual, predicted)),
        "rmse_lkr": float(np.sqrt(mean_squared_error(actual, predicted))),
        "r2": float(r2_score(actual, predicted)),
    }


def train_price_model(
    csv_path,
    manifest_path,
    output_dir,
    synthetic_demo=False,
    test_fraction=0.2,
    random_state=42,
    n_estimators=300,
    shap_sample_size=500,
):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    frame = pd.read_csv(csv_path)
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(frame.columns))
    if missing_columns:
        raise ValueError(
            "Dataset is missing required columns: {}".format(", ".join(missing_columns))
        )
    if frame.empty:
        raise ValueError("Dataset must contain at least one listing")
    if len(frame) < 2:
        raise ValueError("Dataset must contain at least two listings")

    data_origin = _validate_provenance(frame, manifest, synthetic_demo)
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction must be between 0 and 1")
    if n_estimators < 1 or shap_sample_size < 1:
        raise ValueError("n_estimators and shap_sample_size must be positive")

    target = pd.to_numeric(frame[TARGET_COLUMN], errors="raise").to_numpy(dtype=float)
    if not np.isfinite(target).all() or (target <= 0).any():
        raise ValueError("Target prices must be finite positive values")
    features = _prepare_features(frame)
    x_train, x_test, y_train, y_test = train_test_split(
        features,
        target,
        test_size=test_fraction,
        random_state=random_state,
        shuffle=True,
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", "passthrough", list(NUMERIC_FEATURES)),
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore"),
                list(CATEGORICAL_FEATURES),
            ),
        ],
        remainder="drop",
    )
    model = XGBRegressor(
        objective="reg:squarederror",
        eval_metric="mae",
        n_estimators=n_estimators,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_lambda=1.0,
        random_state=random_state,
        n_jobs=4,
        tree_method="hist",
    )
    pipeline = Pipeline(
        [("preprocessor", preprocessor), ("regressor", model)]
    )
    pipeline.fit(x_train, y_train)

    predictions = pipeline.predict(x_test)
    baseline = DummyRegressor(strategy="median")
    baseline.fit(np.zeros((len(y_train), 1)), y_train)
    baseline_predictions = baseline.predict(np.zeros((len(y_test), 1)))

    transformed_test = pipeline.named_steps["preprocessor"].transform(x_test)
    if hasattr(transformed_test, "toarray"):
        transformed_test = transformed_test.toarray()
    explain_count = min(shap_sample_size, len(y_test))
    explain_matrix = transformed_test[:explain_count]
    explainer = shap.TreeExplainer(pipeline.named_steps["regressor"])
    shap_values = explainer.shap_values(explain_matrix)
    feature_names = pipeline.named_steps[
        "preprocessor"
    ].get_feature_names_out()
    mean_abs_shap = np.abs(np.asarray(shap_values)).mean(axis=0)
    importance = pd.DataFrame(
        {
            "feature": feature_names,
            "mean_absolute_shap_lkr": mean_abs_shap,
        }
    ).sort_values("mean_absolute_shap_lkr", ascending=False)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / "xgboost_price_model.joblib"
    metrics_path = output_dir / "evaluation_metrics.json"
    importance_path = output_dir / "shap_feature_importance.csv"
    shap_plot_path = output_dir / "shap_summary.png"
    joblib.dump(pipeline, model_path)
    importance.to_csv(importance_path, index=False)

    plot_rows = importance.head(20).sort_values("mean_absolute_shap_lkr")
    fig, axis = plt.subplots(figsize=(9, max(5, 0.28 * len(plot_rows))))
    axis.barh(
        plot_rows["feature"],
        plot_rows["mean_absolute_shap_lkr"],
        color="#3676a8",
    )
    axis.set_xlabel("Mean absolute SHAP value (LKR)")
    axis.set_title("Synthetic-only XGBoost feature impact")
    fig.tight_layout()
    fig.savefig(shap_plot_path, dpi=160)
    plt.close(fig)

    report = {
        "stage": "C - AI Models",
        "steps": ["7 - feature preparation", "8 - model training", "9 - evaluation and explanation"],
        "model": "XGBoost regressor",
        "data_origin": data_origin,
        "real_market_training_or_validation": data_origin == "real",
        "source_url": manifest.get("source_url", ""),
        "license": manifest.get("license", "unspecified"),
        "rows": int(len(frame)),
        "train_rows": int(len(x_train)),
        "test_rows": int(len(x_test)),
        "test_fraction": float(test_fraction),
        "random_state": int(random_state),
        "target": TARGET_COLUMN,
        "numeric_features": list(NUMERIC_FEATURES),
        "categorical_features": list(CATEGORICAL_FEATURES),
        "model_parameters": {
            "n_estimators": int(n_estimators),
            "max_depth": 6,
            "learning_rate": 0.05,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "reg_lambda": 1.0,
        },
        "test_metrics": {
            "xgboost": _metrics(y_test, predictions),
            "median_baseline": _metrics(y_test, baseline_predictions),
        },
        "shap": {
            "explained_test_rows": int(explain_count),
            "top_features": [
                {
                    "feature": str(row.feature),
                    "mean_absolute_shap_lkr": float(row.mean_absolute_shap_lkr),
                }
                for row in importance.head(10).itertuples(index=False)
            ],
        },
        "artifacts": {
            "model": model_path.name,
            "metrics": metrics_path.name,
            "shap_importance": importance_path.name,
            "shap_plot": shap_plot_path.name,
        },
        "interpretation_note": (
            "If data_origin is synthetic, all scores and explanations describe "
            "only the synthetic fixture and are not real-market evidence."
        ),
    }
    metrics_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(
        description="Train and evaluate the Stage C XGBoost price model."
    )
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed/model_stage_c"))
    parser.add_argument(
        "--synthetic-demo",
        action="store_true",
        help="Allow a synthetic-only model workflow demonstration.",
    )
    args = parser.parse_args()

    result = train_price_model(
        args.csv,
        args.manifest,
        args.output_dir,
        synthetic_demo=args.synthetic_demo,
    )
    metrics = result["test_metrics"]["xgboost"]
    print(
        "Stage C complete: XGBoost MAE={:,.0f} LKR, RMSE={:,.0f} LKR, R2={:.4f} "
        "(data_origin={}).".format(
            metrics["mae_lkr"],
            metrics["rmse_lkr"],
            metrics["r2"],
            result["data_origin"],
        )
    )
    if result["data_origin"] == "synthetic":
        print("Synthetic-only demonstration; not real-market evidence.")


if __name__ == "__main__":
    main()

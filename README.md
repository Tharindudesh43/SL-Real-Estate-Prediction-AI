# Sri Lanka Real Estate Price Prediction

An explainable real-estate price-prediction research project focused initially
on Wattala and verified nearby localities in Gampaha District.

The current implementation includes a listing-normalization pipeline, dataset
validation, an XGBoost training/evaluation workflow, SHAP explanations, and a
visual walkthrough notebook. The current model demonstration uses synthetic
data; it is **not evidence of real-market accuracy**. A real-data model,
prediction API, and user-facing application are not yet complete.

## Study area

The provisional first study area is Wattala and nearby localities:

- Wattala
- Hendala
- Mabola
- Hekitta
- Thelangapatha

Verify locality names and boundaries before treating them as final. See
[`docs/scope.md`](docs/scope.md) for data-handling rules and source feasibility,
and [`docs/project_roadmap.md`](docs/project_roadmap.md) for planned milestones.

## Requirements

- Windows PowerShell
- Python 3.11 (the current development environment)
- Git
- Docker Desktop only if you want to run the optional PostgreSQL/PostGIS and
  Redis services

## Set up the Python environment

From the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The commands below use the virtual-environment interpreter directly, so
activating the environment is not required.

## Validate the synthetic development data

The validator checks the synthetic source dataset and writes a processed copy
and quality report under `data/processed/`:

```powershell
.\.venv\Scripts\python.exe -m pipeline.validate_synthetic_dataset
```

This command uses `data/raw/house_prices_srilanka.csv` and its manifest by
default. It labels the output `synthetic`; **do not use this validator to
prepare real-market data**.

## Run the Stage C synthetic demonstration

```powershell
.\.venv\Scripts\python.exe -m models.train_price_model `
  --csv data/processed/house_prices_srilanka_dev.csv `
  --manifest data/raw/house_prices_srilanka.manifest.json `
  --output-dir data/processed/model_stage_c `
  --synthetic-demo
```

The `--synthetic-demo` flag is required for synthetic input. The command writes
the trained model, evaluation metrics, SHAP feature-importance CSV, and SHAP
plot under `data/processed/model_stage_c/`. These results describe only the
synthetic fixture and must not be reported as real-market performance.

To open the visual walkthrough notebook:

```powershell
.\.venv\Scripts\python.exe -m jupyter lab notebooks/stage_c_xgboost_visual_walkthrough.ipynb
```

In VS Code, you can also open the notebook and select **Run All**.

## Run tests

Run the test suite from the repository root:

```powershell
$env:PYTHONPATH = "crawlers"
.\.venv\Scripts\python.exe -m pytest -q
```

The tests cover synthetic-data validation, listing normalization, crawler
parsing behavior, and the Stage C model workflow. Tests use local fixtures;
they do not require live website crawling.

## Real-data training status

The Stage C trainer currently expects every training row to contain these
columns, with no missing feature values:

```text
district, area, perch, bedrooms, bathrooms, kitchen_area_sqft,
parking_spots, has_garden, has_ac, water_supply, electricity,
floors, year_built, price_lkr, data_origin
```

The target `price_lkr` represents an explicit **total asking price** in LKR,
not a confirmed transaction price or a per-perch quote. Each real row must have
`data_origin=real`; its JSON manifest must identify `data_type` as `real` and
set `approved_for_training` to `true` only when the source is approved for the
intended use. This manifest flag is a pipeline check, not proof of permission.

The current feature schema is house-oriented and includes
`kitchen_area_sqft`; do not substitute built-up area for that field. Validate
the real dataset schema and feature meanings before training. The current
trainer also uses a shuffled random train/test split by default; research
evaluation should consider a time- or location-based holdout and report
limitations.

Example command for a separately prepared, approved dataset:

```powershell
.\.venv\Scripts\python.exe -m models.train_price_model `
  --csv path\to\approved_real_data.csv `
  --manifest path\to\approved_real_data.manifest.json `
  --output-dir data/processed/model_stage_c_real
```

Do not pass `--synthetic-demo` for real data. The real-world dataset and model
evaluation are not yet complete. The record-count and coverage targets in
[`docs/scope.md`](docs/scope.md) are provisional planning targets, not
guarantees of model accuracy.

## Optional local services

The Compose file starts PostgreSQL with PostGIS and Redis. These services are
not required for the Python tests or synthetic model demonstration.

If `.env` does not already exist, copy `.env.example` to `.env` and set local
database values. Then run:

```powershell
docker compose up -d postgres redis
docker compose ps
```

Stop the services with:

```powershell
docker compose down
```

The project does not yet include a completed API or web application.

## Data and generated files

`data/raw/` and `data/processed/` are excluded from Git. Keep source datasets,
manifests, and generated model artifacts local unless they are explicitly
approved for distribution. Do not retain seller contact details, full
addresses, or unnecessary listing descriptions in analysis datasets. Review
[`docs/scope.md`](docs/scope.md) before collecting or preparing data.

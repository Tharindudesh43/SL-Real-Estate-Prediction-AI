# Interim Progress Report — AI Model Stage

## A Wattala-Focused Real-Estate Price Prediction System

**Student name:** [Insert name]  
**Student ID:** [Insert student ID]  
**Programme / institution:** [Insert programme and institution]  
**Supervisor:** [Insert supervisor name]  
**Reporting date:** 7 December 2026

> **Stage C status:** Steps 7–9 have been implemented and executed: feature preparation, XGBoost training, holdout evaluation, and SHAP-based explanation. The experiment used the project's 20,000-row synthetic fixture. It demonstrates a completed model workflow, but its results are not real-market accuracy claims.

## 1. Introduction

The project aims to develop an intelligent real-estate system that can estimate property asking prices and support buyer analysis, initially focusing on Wattala and nearby neighbourhoods in Sri Lanka. The planned system includes a repeatable data pipeline, a documented property dataset, a price-prediction baseline with explanations, legal-risk guidance, and a user-facing application.

The project has progressed from data-pipeline work into the AI-model stage. Stage C now has a reproducible feature-preparation, XGBoost training, evaluation, and SHAP explanation workflow. Because the verified real-listing pilot is not eligible for model training under the documented rules, the run reported here uses the separate synthetic development fixture and is clearly distinguished from real-market model validation.

## 2. Full project concept

The proposed system is a decision-support tool for people comparing residential properties in Wattala and nearby areas. A user would enter a property's price and characteristics, such as property type, plot size, house size where available, rooms, age, facilities, and locality. The system would return an estimated asking-price benchmark, identify the main factors influencing the estimate, and present supplementary buyer guidance. It is intended to support comparison and early research; it is not a formal valuation, legal opinion, or guarantee of a sale price.

The project addresses the difficulty of comparing listings whose prices, units, property attributes, and locality descriptions are inconsistent. The proposed response is a traceable data pipeline that turns appropriately permitted listing information into consistent fields, assesses quality and location, and makes the limitations of each estimate visible.

![End-to-end proposed system and current implementation status](./project_system_overview.png)

*Figure 1. Proposed system architecture. Blue boxes show prototype work; grey boxes show planned work or dependencies awaiting approved real data.*

### 2.1 Intended users and use

The primary intended users are prospective buyers and people comparing residential listings in the initial study area. A user could use the interface to explore how stated property characteristics relate to the model estimate and to identify questions that need independent verification. Researchers or project administrators may use the data-quality and evaluation outputs to monitor coverage and model limitations.

The system should display that listing prices are asking prices unless verified transaction data becomes available. It should not imply that an asking-price estimate is a confirmed sale value. The legal-risk component is planned as a rule-based screening aid that surfaces missing or cautionary information; users must consult qualified professionals for legal decisions.

### 2.2 Proposed system components

| Component | Purpose | Current position |
|---|---|---|
| Permitted listing-data intake | Collect and preserve only fields allowed by each source's terms and project privacy rules | Pilot and source-feasibility work completed; a suitable continuing real-data source remains to be confirmed |
| Normalization and validation | Standardize price basis, property type, measurements, dates, language/locality candidates, and review status | Initial normalization, synthetic fixture validation, and manual pilot review implemented |
| Geospatial enrichment | Verify locality and, where legitimately available, property-point location; derive distances to selected amenities | Schema and locality-name checks exist; property-point geocoding and enrichment are incomplete |
| Dataset versioning and quality reporting | Resolve duplicates, missingness, outliers, and eligibility; record provenance and freeze a reproducible dataset | Pilot outputs and reports exist; Dataset v1.0 is not yet frozen |
| Price-prediction model | Estimate asking price from supported property and location features | XGBoost workflow implemented and run on a synthetic fixture; real-market validation is pending |
| Model explanation | Explain how input features influence an individual estimate and summarize global patterns | SHAP analysis generated for the synthetic experiment; real-listing explanations are pending |
| Buyer guidance | Present limitations and rule-based legal/documentation cautions | Planned; not implemented |
| User-facing application | Collect property inputs and present estimates, explanations, and guidance clearly | Planned; no integrated application is implemented |
| Evaluation | Test data quality, predictive performance, usability, and user understanding | Synthetic model holdout evaluation completed; real-data evaluation and user study remain planned |

### 2.3 Research and engineering objectives

The project will investigate whether a documented property-data pipeline and an explainable gradient-boosted model can support asking-price comparison in the selected study area, once eligible real data is available. The engineering objectives are to:

1. Define a defensible geographic scope and data-use policy.
2. Normalize listing fields without inventing total prices, measurements, dates, or coordinates.
3. Measure extraction and dataset quality using reviewed reference records.
4. Train and compare regression models using a leakage-aware evaluation design.
5. Provide understandable explanations and buyer-facing cautions.
6. Assess whether the final interface communicates estimates and uncertainty responsibly.

The present synthetic experiment demonstrates the training and explanation workflow, not an answer to whether the model predicts actual Wattala prices.

## 3. Project objectives

The full project objectives are to:

1. Define the study area and the required property fields.
2. Assess listing-source feasibility and document collection constraints.
3. Build and test a repeatable listing-normalization and data-validation pipeline.
4. Review a small real-listing pilot and record extraction and data-quality issues.
5. Identify a suitable, permitted source of real listings with property-level location data.
6. Prepare a traceable Dataset v1.0 before beginning real-market model training and evaluation.
7. Train and explain a price model, then evaluate it on an appropriate real-data holdout.
8. Provide buyer-facing estimates and transparent rule-based cautions through a simple web application.
9. Evaluate data quality, predictive performance, and whether users understand the estimates and their limitations.

The project scope document identifies Dataset v1.0, an XGBoost baseline with SHAP explanations, a rule-based legal-risk score, a simple web page, model evaluation, and a user study as intended outcomes. The XGBoost and SHAP workflow is now implemented and run as a synthetic-only development experiment. Real-market model validation, the legal-risk component, user interface, and user study remain future work.

## 4. Work completed

### 4.1 Project scope and data requirements

The initial study area is Wattala and nearby localities, with final neighbourhood names and boundaries still subject to verification. The project has documented rules for separating total asking prices from per-perch quotations, retaining land and house size as distinct measurements, preserving unresolved values for review, and preventing unresolved records from being treated as model-ready.

Privacy and source-use constraints have also been documented. The collection approach excludes seller contact details, full listing addresses, and raw descriptions from the review dataset. Collection must respect source terms and robots rules. The project has not contacted agencies for data.

### 4.2 Real-listing pilot and manual review

A 40-listing Ikman pilot was normalized and reviewed against the live listing pages. The pilot contains 20 land listings and 20 house listings. All 40 records were manually reviewed, and the annotation sheet records the field-level findings without retaining contact details or full addresses.

The review found that listing type, price handling, price basis, land size and unit, and house size and unit matched the source for 40 of 40 reviewed records. Bedrooms matched for 37 of 40 records and bathrooms matched for 38 of 40. Exact locality-candidate text matched for 19 of 40 records; this is a text comparison and should not be interpreted as locality-boundary or geocoding accuracy.

The review also flagged three possible duplicate pairs for investigation, three posting-date discrepancies, and several records that may fall outside the intended study area. These are review flags, not automatically confirmed duplicates or exclusions. The raw pilot has not been altered on the basis of these flags.

### 4.3 Data-quality and locality checks

The pilot quality report records 24 listings with an explicit total asking price and 16 listings quoted only on a per-perch basis. The latter are kept separate; no total price is inferred by multiplying the per-perch price by the plot size. All 40 records have dates whose year was inferred, so date interpretation remains a review concern.

Locality-name validation against the public geoBoundaries GN division dataset found seven name matches, two ambiguous Hendala cases, and 31 unresolved candidates. A locality-name match is not a property coordinate. The pilot pages exposed area polygons but no direct property-point coordinates, so latitude and longitude remain blank for all 40 records. Polygon vertices and centroids are not used as substitutes for property locations.

### 4.4 Pipeline and synthetic development fixture

The repository contains a listing normalizer and a separate validator for a 20,000-row synthetic Sri Lankan house-price dataset. The synthetic fixture has no coordinate columns, contains 133 Wattala rows labelled under Gampaha, and has no duplicate rows in the validation report. Its manifest identifies the source as synthetic and restricts its use to pipeline development, software testing, and explicitly labelled synthetic-only model-workflow demonstrations. It is not treated as real-market training or validation data, and no market-price conclusions are drawn from it.

The database schema defines raw-listing and structured-property tables, including a point-geometry field. The existence of this schema does not mean that point geocoding or the planned data-enrichment work has been completed.

### 4.5 Stage C Steps 7–9: AI model implementation

**Step 7 — Feature preparation.** The pipeline separates nine numeric and four categorical inputs, converts the boolean fields, one-hot encodes categories, and holds out 20% of rows for evaluation using a fixed random seed (42). The target is `price_lkr`. All preprocessing is fitted within the training pipeline to avoid using test rows to fit category encodings.

**Step 8 — Model training.** An XGBoost regressor was trained with 300 trees, depth 6, learning rate 0.05, subsampling, and column sampling. A median-price `DummyRegressor` provides a simple baseline. The fitted preprocessing/model pipeline is saved as `data/processed/model_stage_c/xgboost_price_model.joblib`.

**Step 9 — Evaluation and explanation.** On the synthetic holdout of 4,000 rows, XGBoost achieved an MAE of LKR 1,613,318, an RMSE of LKR 2,458,178, and an R-squared value of 0.9660. The median baseline achieved an MAE of LKR 9,071,274 and an RMSE of LKR 13,871,393. SHAP values were calculated for 500 holdout rows, and a ranked feature-importance CSV and summary plot were generated.

| Synthetic holdout metric | XGBoost | Median baseline |
|---|---:|---:|
| MAE | LKR 1,613,318 | LKR 9,071,274 |
| RMSE | LKR 2,458,178 | LKR 13,871,393 |
| R-squared | 0.9660 | -0.0816 |

The largest mean absolute SHAP attributions in the sampled holdout were `district_Colombo` (LKR 10.93M), `perch` (LKR 7.88M), and `kitchen_area_sqft` (LKR 5.95M). These describe the synthetic fixture's generated relationships only; SHAP importance is not causation, and these attributions must not be interpreted as Wattala market drivers. In particular, `kitchen_area_sqft` is not a verified built-up-area measurement.

![SHAP feature-impact summary from the synthetic-only holdout](../data/processed/model_stage_c/shap_summary.png)

*Figure 2. Mean absolute SHAP feature impacts for the synthetic-only model demonstration; not a real-market result.*

The experiment is reproducible with `python -m models.train_price_model --csv data/processed/house_prices_srilanka_dev.csv --manifest data/raw/house_prices_srilanka.manifest.json --synthetic-demo`. The metrics, model, SHAP values, and plot are stored in `data/processed/model_stage_c/`. Synthetic input is rejected by default unless the explicit `--synthetic-demo` flag is supplied.

## 5. Current progress and preliminary findings

| Area | Verified position |
|---|---|
| Real-listing pilot | 40 listings normalized and manually reviewed |
| Explicit total asking-price targets | 24 of 40 |
| Per-perch-only price quotes | 16 of 40; no inferred totals |
| Property-point coordinates | 0 of 40 |
| Model-ready pilot records | 0 of 40 under current eligibility rules |
| Synthetic development fixture | 20,000 rows with explicit synthetic provenance |
| Stage C Steps 7–9 | Feature pipeline, XGBoost training, holdout evaluation, and SHAP outputs implemented |
| Model evaluation dataset | 16,000 synthetic training rows and 4,000 synthetic test rows |
| Real-market model evaluation | Pending an approved, eligible real-market dataset |

The pilot is useful for testing parsing, normalization, annotation, and quality-control procedures. It is not large or complete enough to support reliable real-market model training. In particular, unresolved location, inferred dates, per-perch-only prices, possible duplicates, and out-of-area questions must be addressed before a defensible modelling dataset can be assembled.

The reported MAE, RMSE, R-squared, and SHAP results are computed measurements from the synthetic holdout, not fabricated estimates. They are not real-listing accuracy scores and do not establish that the system can predict Wattala market prices.

## 6. Challenges and limitations

1. **Property-level geolocation:** The reviewed pilot exposes broad location areas rather than verified property points. This prevents the intended point-level spatial enrichment.
2. **Target-price consistency:** Sixteen pilot records have per-perch-only quotes, not explicit total asking prices for the planned total-price target.
3. **Incomplete and uncertain attributes:** Some bedroom and bathroom values do not match the live pages, while dates, locality candidates, and possible duplicate records need adjudication.
4. **Source suitability:** Candidate sources have not yet been confirmed to provide both suitable data-use permissions and the required location detail. The project scope records source-specific feasibility concerns and avoids ingesting data where training permission is not established.
5. **Synthetic-to-real validity:** The implemented and evaluated model uses a synthetic fixture. Its feature relationships and metrics cannot substitute for evaluation on appropriately licensed real listings.
6. **Provisional dataset targets:** The numerical collection targets in the project guide remain planning values and require confirmation with the supervisor before being treated as commitments.

## 7. Work remaining and plan

The next work will proceed in the following order:

1. Adjudicate the pilot's flagged extraction, date, locality, study-area, and possible duplicate issues while preserving the original raw data.
2. Continue source assessment and confirm both data-use suitability and a method for verifying property-level locations before collecting additional records.
3. Collect and normalize an appropriately permitted real dataset, documenting provenance and keeping unsupported measurements or inferred values explicit.
4. Build Dataset v1.0 only after defining eligibility criteria and resolving or excluding records that fail them.
5. When an approved real dataset is available, map and validate its fields, train the same pipeline only after its schema and eligibility rules are satisfied, and choose a holdout design that avoids time or geographic leakage.
6. Re-evaluate the XGBoost model and SHAP explanations on real listings, then build the legal-risk component, interface, and user study. Report real-market metrics separately from this synthetic experiment.

The sequence is dependent on resolving the real-data and geolocation blockers. No completion dates are included because a confirmed schedule and supervisor-approved targets were not available in the reviewed project materials.

## 8. Conclusion

The project has established a Wattala-focused scope, documented data-handling constraints, implemented normalization and synthetic-data validation support, and completed a manual quality review of the real-listing pilot. Stage C Steps 7–9 are implemented: the feature pipeline and XGBoost model train on a fixed split, compare against a median baseline, calculate evaluation metrics, and produce SHAP explanations. The model, metrics, and explanation artifacts are saved for reproducibility.

This completes the Stage C model-building workflow as a development implementation. The experiment's input is synthetic, however, so it does not complete or validate the real-market Wattala prediction system. Real-market validation remains dependent on an approved dataset with eligible targets and reliable property attributes.

## 9. Full build pathway

The complete project proceeds from source permissions and scope, through
Dataset v1.0, real-data model validation, buyer-guidance rules, a prediction
API, and a user-facing web application, ending with end-to-end testing and a
user study. Optional experiments and dashboards follow only if the core system
is validated and time permits. The milestones, dependencies, and exit
conditions are detailed in [project_roadmap.md](./project_roadmap.md).

## 10. Project materials consulted

- `docs/scope.md` — project scope, collection constraints, data rules, and source-feasibility notes.
- `data/processed/ikman_pilot_quality_report.json` — counts and eligibility findings for the 40-listing pilot.
- `data/processed/ikman_pilot_annotation_template.csv` — manual review results for the pilot.
- `data/processed/house_prices_srilanka_dev_quality_report.json` and `data/raw/house_prices_srilanka.manifest.json` — synthetic fixture validation and provenance.
- `models/train_price_model.py` and `data/processed/model_stage_c/` — Stage C XGBoost model, evaluation metrics, and SHAP artifacts.
- `docs/project_roadmap.md` — end-to-end milestones, dependencies, and exit conditions for building and evaluating the full system.
- `docs/project_system_overview.png` — proposed system architecture and current implementation boundary.
- `pipeline/normalize_listings.py`, `pipeline/validate_synthetic_dataset.py`, and `database/schema.sql` — current pipeline and schema implementation.


# End-to-End Project Roadmap

## Project vision

Build an explainable real-estate decision-support system for comparing
residential asking prices in Wattala and verified nearby localities. The system
will combine a provenance-aware property dataset, a tested price-estimation
model, explanation and buyer-guidance features, and a simple web interface.
It will support preliminary comparison, not act as a professional valuation
or legal opinion.

## Intended user journey

1. A buyer opens the property analysis page.
2. They enter the supported property and location attributes, or select a
   property record from an approved dataset.
3. The application validates the inputs and identifies missing or unsupported
   values.
4. The backend returns a model estimate with an appropriate uncertainty or
   limitation message.
5. The interface explains the main factors influencing the estimate and
   displays relevant rule-based buyer cautions.
6. The buyer uses the information as a comparison aid and independently
   verifies the listing, location, price, and legal documents.

## System design

| Layer | Responsibility | Planned implementation |
|---|---|---|
| Approved data sources | Supply listing attributes and asking prices with appropriate reuse permissions | Source-specific intake; record license, collection date, and field provenance |
| Data pipeline | Parse, normalize, validate, and flag records | Python normalization and validation; preserve unresolved values for review |
| Dataset and geospatial layer | Store eligible properties and verified spatial features | Versioned CSV/database outputs; PostGIS geometry only when a property point is supported |
| Model layer | Predict asking prices and explain model behavior | XGBoost regression, a simple baseline, held-out evaluation, and SHAP explanations |
| Buyer-guidance layer | Surface rule-based cautions and missing information | Transparent rules with clear limitations; not legal advice |
| API layer | Validate requests and return prediction, explanation, and cautions | Typed request/response contract and explicit errors |
| Web interface | Collect inputs and display estimates, explanations, and warnings | Responsive property-analysis page with provenance and limitation disclosures |
| Evaluation layer | Assess data quality, predictive performance, and user experience | Reproducible metrics, error analysis, and a supervised user study |

## Build milestones

### Milestone 1 — Scope, permissions, and source readiness

- Confirm study-area boundaries and the final inclusion rules with the
  supervisor.
- Confirm each data source's terms and permitted use before collecting or
  training on its records.
- Define the asking-price target and allowed feature meanings.
- Keep personal contact information, full addresses, and unnecessary raw
  descriptions out of the analysis dataset.

**Exit condition:** A documented scope, source register, privacy policy, and
data dictionary are approved for collection.

### Milestone 2 — Dataset v1.0 and quality review

- Collect data only from approved sources.
- Normalize price basis, property type, plot and house measurements, dates,
  locality, and provenance.
- Review a gold set and measure extraction accuracy by field.
- Resolve or explicitly exclude duplicates, out-of-area records, invalid
  targets, and unresolved attributes according to documented rules.
- Produce a versioned dataset and a quality report.

**Exit condition:** The dataset meets supervisor-approved eligibility and
quality requirements, and every included row has traceable provenance. Dataset
targets in the project guide are provisional until approved.

### Milestone 3 — Real-data model training and evaluation

- Reuse the implemented feature and model pipeline only after validating the
  real dataset's schema and meanings.
- Compare a median or other simple baseline with XGBoost.
- Select a split strategy that reflects intended use and avoids leakage; where
  appropriate, hold out later listings or geographic groups.
- Report MAE, RMSE, R-squared, error distributions, and performance slices by
  property type and locality when sample sizes support them.
- Use SHAP for global and selected local explanations, and review whether
  explanations are stable and sensible.
- Record model version, dataset version, parameters, and evaluation output.

**Exit condition:** Reproducible real-data evaluation and documented limitations
are reviewed before exposing estimates to users.

### Milestone 4 — Buyer guidance and model API

- Define rule-based legal/documentation cautions with transparent sources and
  boundaries.
- Implement API endpoints for health, supported inputs, prediction, explanation,
  and guidance.
- Validate inputs and return explicit errors for invalid or unsupported
  requests.
- Include model and data version, estimate limitations, and provenance in
  responses.
- Add automated API tests using non-sensitive fixtures.

**Exit condition:** API responses are tested, documented, and do not present
estimates as guaranteed sale prices or legal decisions.

### Milestone 5 — User-facing web application

- Build a responsive form for the model's supported inputs.
- Show the estimate, the meaning and limitations of the estimate, key feature
  influences, and rule-based cautions.
- Explain missing inputs and avoid implying precision unsupported by model
  validation.
- Connect the UI to the API and test the complete user journey.

**Exit condition:** A user can submit a valid property, receive and understand a
prediction and its caveats, and recover clearly from invalid input or service
errors.

### Milestone 6 — System evaluation and handover

- Run end-to-end checks for data, model, API, and interface integration.
- Conduct the approved user study and document its method and findings.
- Review accessibility, privacy, security, and failure handling.
- Prepare final documentation, reproducibility steps, and a demonstration.
- Decide whether optional extensions—LSTM/GNN experiments, a retrieval-based
  buyer-guide agent, market analysis, or dashboards—are justified by evidence
  and remaining time.

**Exit condition:** The supervisor can reproduce the core workflow, and the
final report clearly distinguishes measured findings from limitations and
future work.

## Current verified checkpoint

- Scope and source-feasibility rules are documented in `docs/scope.md`.
- A 40-listing Ikman pilot has been normalized and manually reviewed. It is
  still a pilot and is not the final training dataset.
- A separate 20,000-row synthetic fixture is validated and isolated from real
  listing data.
- Stage C Steps 7–9 have been implemented as a synthetic-only XGBoost workflow,
  including a median baseline, held-out metrics, and SHAP artifacts.
- A basic web application, connected prediction API, rule-based legal guidance,
  approved final dataset, and real-market model evaluation are not yet
  implemented or verified.

## Current reproducible model command

```powershell
python -m models.train_price_model --csv data/processed/house_prices_srilanka_dev.csv --manifest data/raw/house_prices_srilanka.manifest.json --synthetic-demo
```

The explicit `--synthetic-demo` flag is required for the synthetic fixture.
Synthetic results are development evidence only and must not be reported as
real-market model performance.

## Key risks and controls

| Risk | Control |
|---|---|
| Data source does not permit the intended use | Confirm source terms and record approval before ingestion and training |
| Asking prices are mistaken for transaction values | Label outputs as estimates of asking prices unless verified sale data is obtained |
| Locality labels or broad map areas are mistaken for property coordinates | Require supported point-level evidence; never substitute a polygon centroid |
| Synthetic results are mistaken for market accuracy | Keep synthetic provenance in manifests, rows, model reports, and user-facing disclosures |
| Leakage inflates evaluation scores | Fit transforms on training data and use time/geographic holdouts when appropriate |
| Model estimates are treated as professional advice | Show limitations and direct legal or valuation decisions to qualified professionals |
| Optional features displace core validation | Complete the permitted dataset, core model, API, and user evaluation before optional extensions |

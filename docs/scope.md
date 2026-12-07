# Project Scope

## Project

An intelligent real-estate system for price prediction, property analysis, and
buyer guidance, initially studied in Wattala, Sri Lanka.

## Phase 1 objective

Build a repeatable data pipeline and produce Dataset v1.0: cleaned,
geocoded property listings for Wattala and its verified neighbouring areas.
Keep the pipeline extensible to additional areas and listing sources.

## Study area

Initial focus: Wattala and nearby neighbourhoods, including Hendala, Mabola,
Hekitta, and Thelangapatha. Verify neighbourhood spellings and boundaries
against listings and an authoritative map before treating the list as final.

## MVP priorities

### Must have

- Dataset v1.0 and a documented data-quality report.
- XGBoost price-prediction baseline with SHAP explanations.
- Rule-based legal-risk score.
- Simple user-facing web page.
- Model evaluation and user study.

### Should have

- LSTM and GNN model experiments.
- Buyer-guide agent using retrieval-augmented generation.
- Market analysis.

### Nice to have

- Diaspora and administration dashboards.
- Kubernetes deployment.

## Phase 1 data targets (provisional)

These are planning values from the Phase 1 guide, not approved commitments.
Count available listings by source and confirm targets with the supervisor
before widening the scope or treating the numbers as requirements.

| Measure | Minimum target | Good target |
|---|---:|---:|
| Clean records | 1,000 | 2,000-3,000 |
| Neighbourhoods covered | 4 | 6 or more |
| Records with GPS | 80% | 95% |
| Records with price | 80% | 90% |
| Duplicate rate after cleaning | below 15% | below 8% |

The guide also uses approximately 2,000 raw listings from one portal as a
Step 3 milestone. Reconcile this with the final listing count and approved
scope after the initial source survey.

## Data collection constraints

- Follow each source's robots.txt and terms of use; do not bypass blocks.
- Use low request rates and collect only permitted public listing content.
- Enforce a hard per-run item cap; shutdown extensions alone may allow
  already-active requests to finish beyond the configured item count.
- Do not retain seller names, phone numbers, full listing addresses, or raw
  descriptions. Parse only required fields and approved locality candidates
  transiently.
- Preserve raw non-sensitive listing fields before parsing so records can be
  reprocessed.
- Treat listing prices as asking prices, not confirmed sale prices.

## Pilot normalization rules

- Assign `land` or `house` from the category-specific crawl, not from the
  inconsistent source `type_text` field.
- Parse a price into LKR only when the text contains an explicit currency and
  one unambiguous amount. Keep the original text and distinguish total asking
  prices from per-perch quotes; never infer a total asking price from a
  per-perch quote.
- Keep the source's Land size and House size values in separate fields. Map
  only explicitly labelled measurements to plot or built-up area.
- Retain allowlisted neighbourhood candidates extracted from addresses only;
  do not use titles as a fallback. Discard full addresses, leave unsupported
  localities unresolved, and do not infer GPS coordinates from labels.
- Validate locality candidates against the public geoBoundaries Sri Lanka GN
  division dataset sourced from OCHA ROAP and the Survey Department (2019,
  CC BY 3.0 IGO). If a candidate maps to multiple GN divisions, retain the
  ambiguity; name validation alone does not geocode a property.
- The 40-listing Ikman pilot exposes Wattala/Gampaha location polygons but no
  direct listing-point coordinates. Keep latitude/longitude blank; do not
  convert polygon vertices or centroids into property coordinates.
- Treat OpenStreetMap matches as provisional corroboration, not authoritative
  boundaries or property coordinates. Do not contact agencies to request
  geographic data without user approval.
- Resolve month/day posting dates with the per-listing scrape timestamp when
  the source omits the year, and record that the year was inferred.
- Keep records needing unresolved area, date, or location interpretation in the
  pilot output with explicit review reasons; do not treat them as model-ready.
- For a total-price model, mark a row eligible only when it has an explicit
  total asking price, a unique URL, and no outstanding review reasons.

## Pilot annotation

- `data/processed/ikman_pilot_annotation_template.csv` is a blind review sheet
  for the current 40-listing pilot. `record_number` maps to the row order in
  `data/processed/ikman_pilot_normalized.csv`; it intentionally contains no
  listing titles, full addresses, descriptions, or contact details.
- Enter reference values from the source listing only. For
  `coordinate_point_present`, mark `yes` only for an explicit property point;
  broad area polygons do not count. Do not copy contact data or full addresses
  into review notes.
- This 40-row review is an initial pilot, not the guide's 100-200 listing
  hand-labelled evaluation target and not evidence of final field accuracy.

## Synthetic development fixture

- `data/raw/house_prices_srilanka.csv` is synthetic and may be used for pipeline
  development, software tests, and explicitly labelled demonstrations of the
  model-training workflow on synthetic data. Its Wattala rows and any metrics
  from a synthetic-only model are not real-market evidence and must not be used
  for real-market model training, validation, or price claims.
- Validate it with `python -m pipeline.validate_synthetic_dataset`. The
  development copy is kept separate at
  `data/processed/house_prices_srilanka_dev.csv` and each row is marked
  `data_origin=synthetic`.
- Preserve source field meanings: `kitchen_area_sqft` is not a verified
  built-up-area measurement. This fixture has no property coordinates and must
  not be merged into real-listing tables or datasets.

## Alternative source feasibility

- On 2026-12-06, `lamudi.lk` redirected to House.lk. The public
  `/sale/gampaha/wattala/` results page advertised 100 listings: 63 houses, 19
  commercial properties, 12 apartments, 4 villas, and 2 bungalows. These are
  dynamic page counts, not a verified unique-listing total.
- The sampled result cards showed asking prices, property categories,
  Wattala-area labels, and some bedroom, bathroom, and area values; they did
  not show property-point coordinates.
- House.lk's published robots rules include `Disallow: /*-/*`, which appears
  to match its hyphenated `/details/.../` URLs. Detail pages were not fetched.
  Terms pages checked at common paths returned 404, so collection permission
  is unconfirmed. Do not start a crawl or ingest these listings unless access
  conditions are clarified; this source does not currently meet the
  point-coordinate requirement.
- A follow-up check of LankaPropertyWeb found a public sitemap index, but its
  property sitemap timed out through the page fetcher and returned 403 through
  a direct request. The Wattala area page returned generic cross-links rather
  than a usable listing sample; a guessed legacy detail URL and the sitemap's
  Gampaha map URL both returned 404. The sitemap's map entries were last
  modified in 2024. Although its robots file explicitly allows
  `/property_details-*.html`, there is no verified live Wattala detail URL or
  evidence of property-point coordinates yet. Do not treat this as a confirmed
  ingest source.
- RealEstate.lk was checked as another candidate. Its robots.txt allows page
  access but sets `ai-train=no` and `use=reference`; because this project needs
  model training, do not ingest its listing data for the dataset without
  separate permission. Its Wattala results page advertised six listings with
  prices and basic property attributes, but no property-point coordinates were
  visible in the rendered page.

## Decisions pending approval

- Final neighbourhood list and geographic boundary.
- Sources to include and their available listing counts.
- Final raw and clean dataset targets.
- Supervisor approval of the Phase 1 scope.

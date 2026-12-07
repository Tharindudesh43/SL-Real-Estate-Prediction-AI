import argparse
import csv
import json
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path


REQUIRED_COLUMNS = (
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
)
NUMERIC_COLUMNS = (
    "perch",
    "bedrooms",
    "bathrooms",
    "kitchen_area_sqft",
    "parking_spots",
    "floors",
    "year_built",
    "price_lkr",
)
BOOLEAN_COLUMNS = ("has_garden", "has_ac")
POSITIVE_COLUMNS = ("perch", "bedrooms", "bathrooms", "kitchen_area_sqft", "floors", "price_lkr")


def _validate_numeric(value, column, row_number):
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(
            "Invalid {} value on row {}".format(column, row_number)
        ) from exc
    if not number.is_finite() or number < 0:
        raise ValueError(
            "Invalid {} value on row {}".format(column, row_number)
        )
    if column in POSITIVE_COLUMNS and number == 0:
        raise ValueError(
            "{} must be positive on row {}".format(column, row_number)
        )
    if column == "year_built" and number != number.to_integral_value():
        raise ValueError("year_built must be an integer on row {}".format(row_number))
    return number


def prepare_synthetic_dataset(input_csv, manifest_json, output_csv, report_json):
    manifest = json.loads(Path(manifest_json).read_text(encoding="utf-8"))
    if manifest.get("data_type") != "synthetic":
        raise ValueError("Input manifest must identify the dataset as synthetic")

    input_csv = Path(input_csv)
    output_csv = Path(output_csv)
    report_json = Path(report_json)
    with input_csv.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames or []
        missing_columns = [column for column in REQUIRED_COLUMNS if column not in columns]
        if missing_columns:
            raise ValueError(
                "Input CSV is missing required columns: {}".format(
                    ", ".join(missing_columns)
                )
            )
        if "data_origin" in columns:
            raise ValueError("Input CSV already contains a data_origin column")
        rows = list(reader)

    missing_counts = Counter()
    district_counts = Counter()
    wattala_rows_by_district = Counter()
    seen_rows = set()
    duplicate_rows = 0

    for row_number, row in enumerate(rows, start=2):
        for column in columns:
            value = (row.get(column) or "").strip()
            if not value:
                missing_counts[column] += 1
                continue
            if column in NUMERIC_COLUMNS:
                _validate_numeric(value, column, row_number)
            elif column in BOOLEAN_COLUMNS and value.upper() not in ("TRUE", "FALSE"):
                raise ValueError(
                    "Invalid {} value on row {}".format(column, row_number)
                )

        district = (row.get("district") or "").strip()
        area = (row.get("area") or "").strip()
        if district:
            district_counts[district] += 1
        if area.casefold() == "wattala":
            wattala_rows_by_district[district or "unresolved"] += 1

        row_key = tuple((row.get(column) or "").strip() for column in columns)
        if row_key in seen_rows:
            duplicate_rows += 1
        seen_rows.add(row_key)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    report_json.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns + ["data_origin"])
        writer.writeheader()
        for row in rows:
            writer.writerow(dict(row, data_origin="synthetic"))

    coordinate_columns = [
        column for column in columns
        if column.casefold() in ("lat", "latitude", "lon", "lng", "longitude")
    ]
    report = {
        "data_origin": "synthetic",
        "license": manifest.get("license", "unspecified"),
        "source_url": manifest.get("source_url", ""),
        "development_only": True,
        "real_market_training_eligible": False,
        "row_count": len(rows),
        "columns": columns,
        "missing_counts": dict(sorted(missing_counts.items())),
        "duplicate_row_count": duplicate_rows,
        "district_counts": dict(sorted(district_counts.items())),
        "wattala_rows_by_district": dict(sorted(wattala_rows_by_district.items())),
        "coordinate_columns_present": coordinate_columns,
    }
    report_json.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report


def main():
    parser = argparse.ArgumentParser(
        description="Validate the synthetic Sri Lanka development dataset."
    )
    parser.add_argument(
        "--input-csv",
        type=Path,
        default=Path("data/raw/house_prices_srilanka.csv"),
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("data/raw/house_prices_srilanka.manifest.json"),
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path("data/processed/house_prices_srilanka_dev.csv"),
    )
    parser.add_argument(
        "--report-json",
        type=Path,
        default=Path("data/processed/house_prices_srilanka_dev_quality_report.json"),
    )
    args = parser.parse_args()

    report = prepare_synthetic_dataset(
        args.input_csv,
        args.manifest,
        args.output_csv,
        args.report_json,
    )
    print(
        "Validated {} synthetic rows; {} duplicate rows; {} Wattala rows.".format(
            report["row_count"],
            report["duplicate_row_count"],
            sum(report["wattala_rows_by_district"].values()),
        )
    )


if __name__ == "__main__":
    main()

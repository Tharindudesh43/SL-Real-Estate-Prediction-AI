import argparse
import csv
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path


PERCH_TO_SQFT = Decimal("272.25")
SRI_LANKA_TIMEZONE = timezone(timedelta(hours=5, minutes=30))
NUMBER_PATTERN = re.compile(r"\d[\d,]*(?:\.\d+)?")
PRICE_PATTERN = re.compile(r"\b(?:rs\.?|lkr)\s*(\d[\d,]*(?:\.\d+)?)", re.IGNORECASE)
AREA_PATTERN = re.compile(
    r"^\s*(\d[\d,]*(?:\.\d+)?)\s*"
    r"(perch(?:es)?|sq\.?\s*ft\.?|sqft|square\s*feet)\b",
    re.IGNORECASE,
)
MULTIPLIER_PATTERN = re.compile(
    r"\b(?:k|m|mn|million|crore|lakhs?)\b", re.IGNORECASE
)
PER_PERCH_PATTERN = re.compile(r"\bper\s+perch(?:es)?\b", re.IGNORECASE)
PER_OTHER_UNIT_PATTERN = re.compile(
    r"\bper\s+(?:sq\.?\s*ft\.?|square\s*feet|acre)\b", re.IGNORECASE
)
LOCALITY_GN_DIVISIONS = {
    "hekitta": ("Hekitta",),
    "hendala": ("Hendala North", "Hendala South"),
    "mabola": ("Mabola",),
}
LOCALITY_BOUNDARY_REFERENCE = {
    "boundary_source": "OCHA ROAP, Survey Department of Sri Lanka",
    "gn_boundary_dataset": "geoBoundaries LKA ADM4, 2019",
    "wattala_ds_boundary_dataset": "geoBoundaries LKA ADM3, 2020",
    "license": "CC BY 3.0 IGO",
    "source_urls": [
        "https://www.geoboundaries.org/api/current/gbOpen/LKA/ADM4/",
        "https://www.geoboundaries.org/api/current/gbOpen/LKA/ADM3/",
    ],
}

CSV_FIELDS = [
    "source",
    "url",
    "listing_type",
    "title",
    "price_text",
    "price_lkr",
    "price_basis",
    "price_target_status",
    "price_per_perch_lkr",
    "location_text",
    "locality_label",
    "district_label",
    "locality_candidate",
    "locality_validation_status",
    "gn_division_matches",
    "location_status",
    "latitude",
    "longitude",
    "size_text",
    "size_value",
    "size_unit",
    "area_basis",
    "land_size_text",
    "land_size_value",
    "land_size_unit",
    "land_perches",
    "land_sqft",
    "house_size_text",
    "house_size_value",
    "house_size_unit",
    "house_size_sqft",
    "house_area_basis",
    "bedrooms",
    "bathrooms",
    "bedrooms_text",
    "bathrooms_text",
    "type_text",
    "posted_text",
    "scraped_at",
    "listed_date",
    "date_precision",
    "needs_review",
    "review_reasons",
    "model_eligibility_status",
    "model_eligibility_reasons",
    "is_duplicate",
]


def _decimal(value):
    try:
        return Decimal(value.replace(",", ""))
    except (InvalidOperation, AttributeError):
        return None


def parse_price(price_text):
    text = str(price_text or "").strip()
    if not text or MULTIPLIER_PATTERN.search(text):
        return None, "unparsed"

    number_tokens = NUMBER_PATTERN.findall(text)
    matches = list(PRICE_PATTERN.finditer(text))
    if len(number_tokens) != 1 or len(matches) != 1:
        return None, "unparsed"

    amount = _decimal(matches[0].group(1))
    if amount is None or amount <= 0:
        return None, "unparsed"
    if PER_PERCH_PATTERN.search(text):
        return amount, "per_perch"
    if PER_OTHER_UNIT_PATTERN.search(text):
        return amount, "per_other_unit"
    return amount, "total_asking"


def parse_area(size_text):
    text = str(size_text or "").strip()
    if not text:
        return None, None

    matches = list(AREA_PATTERN.finditer(text))
    number_tokens = NUMBER_PATTERN.findall(text)
    if len(matches) != 1 or len(number_tokens) != 1:
        return None, None

    value = _decimal(matches[0].group(1))
    if value is None or value <= 0:
        return None, None

    unit_text = matches[0].group(2).lower().replace(".", "").strip()
    if "perch" in unit_text:
        return value, "perch"
    if unit_text in ("sq ft", "sqft", "square feet"):
        return value, "sqft"
    return None, None


def _parse_count(value):
    text = str(value or "").strip()
    if not re.fullmatch(r"\d{1,2}", text):
        return None
    return int(text)


def _decimal_text(value):
    return "" if value is None else format(value, "f")


def _rounded(value, decimal_places):
    quantum = Decimal(1).scaleb(-decimal_places)
    return value.quantize(quantum, rounding=ROUND_HALF_UP)


def _validate_locality_candidate(candidate):
    if not candidate:
        return "unresolved", ""

    matches = LOCALITY_GN_DIVISIONS.get(candidate.casefold(), ())
    if not matches:
        return "unverified", ""
    if len(matches) == 1:
        return "gn_division_match", matches[0]
    return "gn_division_ambiguous", ";".join(matches)


def _set_model_eligibility(record):
    if record["price_basis"] == "total_asking" and record["price_lkr"]:
        target_status = "explicit_total"
    elif record["price_basis"] in ("per_perch", "per_other_unit"):
        target_status = "unit_price_only"
    else:
        target_status = "unparsed_or_missing"

    blockers = []
    if target_status != "explicit_total":
        blockers.append("no_explicit_total_price_target")
    blockers.extend(
        reason for reason in record["review_reasons"].split(";") if reason
    )
    blockers = list(dict.fromkeys(blockers))

    record["price_target_status"] = target_status
    record["model_eligibility_status"] = "eligible" if not blockers else "blocked"
    record["model_eligibility_reasons"] = ";".join(blockers)


def _parse_scraped_at(value):
    try:
        scraped_at = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if scraped_at.tzinfo is None:
        scraped_at = scraped_at.replace(tzinfo=SRI_LANKA_TIMEZONE)
    return scraped_at.astimezone(SRI_LANKA_TIMEZONE)


def _parse_posted_date(posted_text, scraped_at_text):
    text = str(posted_text or "").strip()
    if not text:
        return "", "missing"

    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat(), "explicit"
    except ValueError:
        try:
            return datetime.strptime(text, "%Y-%m-%d").date().isoformat(), "explicit"
        except ValueError:
            pass

    scraped_at = _parse_scraped_at(scraped_at_text)
    if scraped_at is None:
        return "", "unresolved"

    lowered = text.lower()
    if lowered.startswith("today"):
        return scraped_at.date().isoformat(), "relative_estimate"
    if lowered.startswith("yesterday"):
        return (scraped_at.date() - timedelta(days=1)).isoformat(), "relative_estimate"

    relative_match = re.search(
        r"\b(\d+)\s+(days?|hours?|minutes?)\s+ago\b", lowered
    )
    if relative_match:
        amount = int(relative_match.group(1))
        unit = relative_match.group(2)
        if unit.startswith("day"):
            delta = timedelta(days=amount)
        elif unit.startswith("hour"):
            delta = timedelta(hours=amount)
        else:
            delta = timedelta(minutes=amount)
        return (scraped_at - delta).date().isoformat(), "relative_estimate"

    try:
        posted_at = datetime.strptime(text, "%d %b %I:%M %p")
    except ValueError:
        return "", "unresolved"

    posted_at = posted_at.replace(year=scraped_at.year)
    if posted_at.date() > scraped_at.date():
        posted_at = posted_at.replace(year=scraped_at.year - 1)
    return posted_at.date().isoformat(), "year_inferred"


def normalize_record(record, listing_type):
    if listing_type not in ("land", "house"):
        raise ValueError("listing_type must be 'land' or 'house'")
    if not record.get("url"):
        raise ValueError("raw listing is missing its URL")

    reasons = []
    quoted_price, price_basis = parse_price(record.get("price_text"))
    price_lkr = quoted_price if price_basis == "total_asking" else None

    size_text = str(record.get("size_text") or "").strip()
    land_size_text = str(record.get("land_size_text") or "").strip()
    house_size_text = str(record.get("house_size_text") or "").strip()
    if size_text in (land_size_text, house_size_text):
        size_value, size_unit = None, None
    else:
        size_value, size_unit = parse_area(size_text)
    if listing_type == "land" and not land_size_text:
        land_size_text = size_text
    land_size_value, land_size_unit = parse_area(land_size_text)
    house_size_value, house_size_unit = parse_area(house_size_text)

    land_perches = None
    land_sqft = None
    area_basis = "land_area" if land_size_value is not None else "unverified"
    if land_size_value is not None and land_size_unit == "perch":
        land_perches = land_size_value
        land_sqft = _rounded(land_size_value * PERCH_TO_SQFT, 2)
    elif land_size_value is not None and land_size_unit == "sqft":
        land_sqft = land_size_value
        land_perches = _rounded(land_size_value / PERCH_TO_SQFT, 3)
    else:
        reasons.append("land_area_missing_or_unparsed")

    house_size_sqft = None
    house_area_basis = "not_applicable" if listing_type == "land" else "unverified"
    if listing_type == "house":
        if house_size_value is not None and house_size_unit == "sqft":
            house_size_sqft = _rounded(house_size_value, 2)
            house_area_basis = "built_up_area"
        else:
            reasons.append("house_area_basis_unverified")

    if price_basis == "unparsed":
        reasons.append("asking_price_unparsed")
    elif price_basis == "per_perch":
        reasons.append("asking_price_per_perch_no_total")
    elif price_basis == "per_other_unit":
        reasons.append("asking_price_other_unit_no_total")

    price_per_perch = None
    if price_basis == "per_perch":
        price_per_perch = quoted_price
    elif price_lkr is not None and land_perches is not None:
        price_per_perch = _rounded(price_lkr / land_perches, 2)

    location_parts = [
        part.strip() for part in str(record.get("location_text") or "").split(",")
        if part.strip()
    ]
    locality_label = location_parts[0] if location_parts else ""
    district_label = location_parts[1] if len(location_parts) > 1 else ""
    locality_candidate = str(record.get("locality_candidate") or "").strip()
    locality_validation_status, gn_division_matches = _validate_locality_candidate(
        locality_candidate
    )
    if locality_validation_status == "unverified":
        reasons.append("locality_candidate_unverified")
    elif locality_validation_status == "gn_division_ambiguous":
        reasons.append("locality_candidate_ambiguous_gn_division")
    if locality_label and district_label:
        location_status = (
            "address_candidate_not_geocoded"
            if locality_candidate
            else "source_labels_not_geocoded"
        )
        reasons.append("location_not_geocoded")
    else:
        location_status = "incomplete_source_label"
        reasons.append("location_label_incomplete")

    bedrooms = _parse_count(record.get("bedrooms_text"))
    bathrooms = _parse_count(record.get("bathrooms_text"))
    if listing_type == "house":
        if bedrooms is None:
            reasons.append("bedrooms_missing_or_unparsed")
        if bathrooms is None:
            reasons.append("bathrooms_missing_or_unparsed")
    elif bedrooms is not None or bathrooms is not None:
        reasons.append("land_listing_room_counts_need_review")

    posted_text = str(record.get("posted_text") or "").strip()
    scraped_at = str(record.get("scraped_at") or "").strip()
    listed_date, date_precision = _parse_posted_date(posted_text, scraped_at)
    if date_precision == "missing":
        reasons.append("posted_date_missing")
    elif date_precision == "unresolved":
        reasons.append("posted_date_unresolved")
    elif date_precision == "year_inferred":
        reasons.append("posted_date_year_inferred")
    elif date_precision == "relative_estimate":
        reasons.append("posted_date_relative_estimate")

    normalized = {
        "source": str(record.get("source") or ""),
        "url": str(record["url"]).strip(),
        "listing_type": listing_type,
        "title": str(record.get("title") or "").strip(),
        "price_text": str(record.get("price_text") or "").strip(),
        "price_lkr": _decimal_text(_rounded(price_lkr, 2) if price_lkr is not None else None),
        "price_basis": price_basis,
        "price_target_status": "",
        "price_per_perch_lkr": _decimal_text(
            _rounded(price_per_perch, 2) if price_per_perch is not None else None
        ),
        "location_text": str(record.get("location_text") or "").strip(),
        "locality_label": locality_label,
        "district_label": district_label,
        "locality_candidate": locality_candidate,
        "locality_validation_status": locality_validation_status,
        "gn_division_matches": gn_division_matches,
        "location_status": location_status,
        "latitude": "",
        "longitude": "",
        "size_text": size_text,
        "size_value": _decimal_text(size_value),
        "size_unit": size_unit or "",
        "area_basis": area_basis,
        "land_size_text": land_size_text,
        "land_size_value": _decimal_text(land_size_value),
        "land_size_unit": land_size_unit or "",
        "land_perches": _decimal_text(
            _rounded(land_perches, 3) if land_perches is not None else None
        ),
        "land_sqft": _decimal_text(land_sqft),
        "house_size_text": house_size_text,
        "house_size_value": _decimal_text(house_size_value),
        "house_size_unit": house_size_unit or "",
        "house_size_sqft": _decimal_text(house_size_sqft),
        "house_area_basis": house_area_basis,
        "bedrooms": "" if bedrooms is None else bedrooms,
        "bathrooms": "" if bathrooms is None else bathrooms,
        "bedrooms_text": str(record.get("bedrooms_text") or "").strip(),
        "bathrooms_text": str(record.get("bathrooms_text") or "").strip(),
        "type_text": str(record.get("type_text") or "").strip(),
        "posted_text": posted_text,
        "scraped_at": scraped_at,
        "listed_date": listed_date,
        "date_precision": date_precision,
        "needs_review": bool(reasons),
        "review_reasons": ";".join(reasons),
        "model_eligibility_status": "",
        "model_eligibility_reasons": "",
        "is_duplicate": False,
    }
    _set_model_eligibility(normalized)
    return normalized


def normalize_pilots(land_records, house_records):
    normalized = []
    seen_urls = set()
    for listing_type, records in (("land", land_records), ("house", house_records)):
        if not isinstance(records, list):
            raise ValueError("{} input must be a JSON array".format(listing_type))
        for record in records:
            record_listing_type = record.get("listing_type")
            if record_listing_type and record_listing_type != listing_type:
                raise ValueError(
                    "listing type mismatch for {}".format(record.get("url", "<missing URL>"))
                )
            item = normalize_record(record, listing_type)
            if item["url"] in seen_urls:
                item["is_duplicate"] = True
                item["needs_review"] = True
                reasons = [reason for reason in item["review_reasons"].split(";") if reason]
                reasons.append("duplicate_url")
                item["review_reasons"] = ";".join(reasons)
            _set_model_eligibility(item)
            seen_urls.add(item["url"])
            normalized.append(item)
    return normalized


def build_quality_report(records):
    reason_counts = Counter()
    for record in records:
        reason_counts.update(
            reason for reason in record["review_reasons"].split(";") if reason
        )

    countable_fields = (
        "price_lkr",
        "size_value",
        "land_size_value",
        "land_perches",
        "land_sqft",
        "house_size_value",
        "house_size_sqft",
        "price_per_perch_lkr",
        "bedrooms",
        "bathrooms",
        "locality_label",
        "district_label",
        "latitude",
        "longitude",
        "listed_date",
    )
    field_completeness = {
        field: sum(record[field] not in ("", None) for record in records)
        for field in countable_fields
    }
    eligibility_reasons = Counter()
    for record in records:
        eligibility_reasons.update(
            reason
            for reason in record["model_eligibility_reasons"].split(";")
            if reason
        )
    locality_match_counts = Counter(
        record["gn_division_matches"] or "unresolved" for record in records
    )
    return {
        "row_count": len(records),
        "distinct_url_count": len({record["url"] for record in records}),
        "duplicate_row_count": sum(record["is_duplicate"] for record in records),
        "needs_review_count": sum(record["needs_review"] for record in records),
        "model_eligibility": {
            "status_counts": dict(
                Counter(record["model_eligibility_status"] for record in records)
            ),
            "price_target_status_counts": dict(
                Counter(record["price_target_status"] for record in records)
            ),
            "blocker_counts": dict(sorted(eligibility_reasons.items())),
        },
        "property_type_counts": dict(Counter(record["listing_type"] for record in records)),
        "price_basis_counts": dict(Counter(record["price_basis"] for record in records)),
        "area_basis_counts": dict(Counter(record["area_basis"] for record in records)),
        "house_area_basis_counts": dict(
            Counter(record["house_area_basis"] for record in records)
        ),
        "date_precision_counts": dict(
            Counter(record["date_precision"] for record in records)
        ),
        "review_reason_counts": dict(sorted(reason_counts.items())),
        "field_non_empty_counts": field_completeness,
        "location_label_counts": dict(
            Counter(record["location_text"] for record in records)
        ),
        "locality_candidate_counts": dict(
            Counter(record["locality_candidate"] or "unresolved" for record in records)
        ),
        "locality_validation_status_counts": dict(
            Counter(record["locality_validation_status"] for record in records)
        ),
        "gn_division_match_counts": dict(locality_match_counts),
        "locality_boundary_reference": LOCALITY_BOUNDARY_REFERENCE,
        "raw_descriptions_retained": False,
    }


def write_outputs(records, output_csv, report_json):
    output_csv = Path(output_csv)
    report_json = Path(report_json)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    report_json.parent.mkdir(parents=True, exist_ok=True)

    with output_csv.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(records)

    report = build_quality_report(records)
    report_json.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report


def main():
    parser = argparse.ArgumentParser(
        description="Normalize the bounded Ikman land and house pilot exports."
    )
    parser.add_argument("--land-input", type=Path, required=True)
    parser.add_argument("--house-input", type=Path, required=True)
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path("data/processed/ikman_pilot_normalized.csv"),
    )
    parser.add_argument(
        "--report-json",
        type=Path,
        default=Path("data/processed/ikman_pilot_quality_report.json"),
    )
    args = parser.parse_args()

    land_records = json.loads(args.land_input.read_text(encoding="utf-8"))
    house_records = json.loads(args.house_input.read_text(encoding="utf-8"))
    records = normalize_pilots(land_records, house_records)
    report = write_outputs(records, args.output_csv, args.report_json)
    print(
        "Wrote {} normalized records; {} need review.".format(
            report["row_count"], report["needs_review_count"]
        )
    )


if __name__ == "__main__":
    main()

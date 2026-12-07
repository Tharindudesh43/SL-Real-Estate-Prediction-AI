import unittest
from decimal import Decimal

from pipeline.normalize_listings import (
    build_quality_report,
    normalize_record,
    parse_area,
    parse_price,
)


class ListingNormalizationTests(unittest.TestCase):
    def test_parse_price_requires_one_explicit_total_amount(self):
        self.assertEqual(
            parse_price("Rs 56,000,000"),
            (Decimal("56000000"), "total_asking"),
        )
        self.assertEqual(
            parse_price("Rs 5,000,000 - 6,000,000"),
            (None, "unparsed"),
        )

    def test_parse_price_identifies_per_perch_quotes(self):
        self.assertEqual(
            parse_price("LKR 1,250,000 per perch"),
            (Decimal("1250000"), "per_perch"),
        )

    def test_parse_area_normalizes_supported_units(self):
        self.assertEqual(parse_area("14.5 perches"), (Decimal("14.5"), "perch"))
        self.assertEqual(parse_area("2,722.5 sq. ft."), (Decimal("2722.5"), "sqft"))

    def test_land_area_maps_to_land_fields_and_converts_units(self):
        record = {
            "source": "ikman",
            "url": "https://ikman.lk/en/ad/land",
            "price_text": "Rs 56,000,000",
            "location_text": "Wattala , Gampaha",
            "size_text": "14 perches",
            "posted_text": "7 days",
        }

        normalized = normalize_record(record, "land")

        self.assertEqual(normalized["price_lkr"], "56000000.00")
        self.assertEqual(normalized["land_perches"], "14.000")
        self.assertEqual(normalized["land_sqft"], "3811.50")
        self.assertEqual(normalized["price_per_perch_lkr"], "4000000.00")
        self.assertIn("location_not_geocoded", normalized["review_reasons"])
        self.assertIn("posted_date_unresolved", normalized["review_reasons"])

    def test_per_perch_quote_is_not_recorded_as_a_total_price(self):
        record = {
            "source": "ikman",
            "url": "https://ikman.lk/en/ad/land-rate",
            "price_text": "Rs 1,250,000 per perch",
            "location_text": "Wattala , Gampaha",
            "size_text": "14 perches",
        }

        normalized = normalize_record(record, "land")

        self.assertEqual(normalized["price_lkr"], "")
        self.assertEqual(normalized["price_per_perch_lkr"], "1250000.00")
        self.assertIn(
            "asking_price_per_perch_no_total",
            normalized["review_reasons"],
        )
        self.assertEqual(normalized["price_target_status"], "unit_price_only")
        self.assertEqual(normalized["model_eligibility_status"], "blocked")
        self.assertIn(
            "no_explicit_total_price_target",
            normalized["model_eligibility_reasons"],
        )

    def test_eligibility_report_separates_price_targets_and_review_blockers(self):
        total_price = normalize_record(
            {
                "source": "ikman",
                "url": "https://ikman.lk/en/ad/total-price",
                "price_text": "Rs 56,000,000",
                "location_text": "Wattala , Gampaha",
                "size_text": "14 perches",
                "posted_text": "2026-01-03",
            },
            "land",
        )
        per_perch = normalize_record(
            {
                "source": "ikman",
                "url": "https://ikman.lk/en/ad/per-perch",
                "price_text": "Rs 1,250,000 per perch",
                "location_text": "Wattala , Gampaha",
                "size_text": "14 perches",
                "posted_text": "2026-01-03",
            },
            "land",
        )

        report = build_quality_report([total_price, per_perch])

        self.assertEqual(total_price["price_target_status"], "explicit_total")
        self.assertEqual(total_price["model_eligibility_status"], "blocked")
        self.assertIn(
            "location_not_geocoded",
            total_price["model_eligibility_reasons"],
        )
        self.assertEqual(
            report["model_eligibility"]["price_target_status_counts"],
            {"explicit_total": 1, "unit_price_only": 1},
        )
        self.assertEqual(
            report["model_eligibility"]["status_counts"],
            {"blocked": 2},
        )
        self.assertEqual(
            report["model_eligibility"]["blocker_counts"][
                "no_explicit_total_price_target"
            ],
            1,
        )

    def test_locality_candidates_match_gn_names_without_assigning_coordinates(self):
        mabola = normalize_record(
            {
                "url": "https://ikman.lk/en/ad/mabola",
                "location_text": "Wattala , Gampaha",
                "locality_candidate": "Mabola",
            },
            "land",
        )
        hendala = normalize_record(
            {
                "url": "https://ikman.lk/en/ad/hendala",
                "location_text": "Wattala , Gampaha",
                "locality_candidate": "Hendala",
            },
            "land",
        )

        self.assertEqual(mabola["locality_validation_status"], "gn_division_match")
        self.assertEqual(mabola["gn_division_matches"], "Mabola")
        self.assertNotIn("locality_candidate_unverified", mabola["review_reasons"])
        self.assertEqual(hendala["locality_validation_status"], "gn_division_ambiguous")
        self.assertEqual(
            hendala["gn_division_matches"],
            "Hendala North;Hendala South",
        )
        self.assertIn(
            "locality_candidate_ambiguous_gn_division",
            hendala["review_reasons"],
        )
        for record in (mabola, hendala):
            self.assertEqual(record["latitude"], "")
            self.assertEqual(record["longitude"], "")
            self.assertIn("location_not_geocoded", record["review_reasons"])
        report = build_quality_report([mabola, hendala])
        self.assertEqual(
            report["locality_validation_status_counts"],
            {"gn_division_match": 1, "gn_division_ambiguous": 1},
        )

    def test_house_plot_and_floor_area_are_normalized_separately(self):
        record = {
            "source": "ikman",
            "url": "https://ikman.lk/en/ad/house",
            "price_text": "Rs 56,000,000",
            "location_text": "Wattala , Gampaha",
            "size_text": "7 perches",
            "land_size_text": "7 perches",
            "house_size_text": "718 sqft",
            "locality_candidate": "Mabola",
            "bedrooms_text": "3",
            "bathrooms_text": "2",
            "posted_text": "04 Dec 12:50 pm",
            "scraped_at": "2026-12-05T16:30:00+00:00",
        }

        normalized = normalize_record(record, "house")

        self.assertEqual(normalized["area_basis"], "land_area")
        self.assertEqual(normalized["land_perches"], "7.000")
        self.assertEqual(normalized["house_size_sqft"], "718.00")
        self.assertEqual(normalized["house_area_basis"], "built_up_area")
        self.assertEqual(normalized["size_value"], "")
        self.assertEqual(normalized["bedrooms"], 3)
        self.assertEqual(normalized["bathrooms"], 2)
        self.assertEqual(normalized["listed_date"], "2026-12-04")
        self.assertEqual(normalized["date_precision"], "year_inferred")
        self.assertEqual(normalized["locality_candidate"], "Mabola")
        self.assertIn("location_not_geocoded", normalized["review_reasons"])

    def test_year_inference_handles_new_year_boundary(self):
        record = {
            "url": "https://ikman.lk/en/ad/land",
            "posted_text": "31 Dec 10:00 am",
            "scraped_at": "2027-01-02T08:00:00+00:00",
        }

        normalized = normalize_record(record, "land")

        self.assertEqual(normalized["listed_date"], "2026-12-31")

    def test_room_counts_on_land_are_preserved_but_flagged(self):
        record = {
            "source": "ikman",
            "url": "https://ikman.lk/en/ad/land-with-house",
            "price_text": "Rs 56,000,000",
            "location_text": "Wattala , Gampaha",
            "size_text": "14 perches",
            "bedrooms_text": "2",
        }

        normalized = normalize_record(record, "land")

        self.assertEqual(normalized["bedrooms"], 2)
        self.assertEqual(normalized["bedrooms_text"], "2")
        self.assertIn(
            "land_listing_room_counts_need_review",
            normalized["review_reasons"],
        )


if __name__ == "__main__":
    unittest.main()

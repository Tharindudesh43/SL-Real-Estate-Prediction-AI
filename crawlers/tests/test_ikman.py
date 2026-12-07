import json
import unittest
from datetime import datetime

from scrapy.http import HtmlResponse

from portals.spiders.ikman import IkmanSpider


class IkmanSpiderTests(unittest.TestCase):
    def test_parse_listing_uses_category_when_property_type_is_unavailable(self):
        initial_data = {
            "adDetail": {
                "data": {
                    "ad": {
                        "properties": [],
                        "category": {"name": "Houses For Sale"},
                    }
                }
            }
        }
        body = (
            "<html><script>window.initialData = "
            + json.dumps(initial_data)
            + ";</script></html>"
        )
        response = HtmlResponse(
            url="https://ikman.lk/en/ad/example",
            body=body.encode("utf-8"),
            encoding="utf-8",
        )

        item = next(IkmanSpider().parse_listing(response))

        self.assertEqual(item["type_text"], "Houses For Sale")

    def test_parse_listing_extracts_room_counts_from_description(self):
        initial_data = {
            "adDetail": {
                "data": {
                    "ad": {
                        "description": "Existing structure: 4 Bedrooms / 2 Bathrooms.",
                        "properties": [],
                    }
                }
            }
        }
        body = (
            "<html><script>window.initialData = "
            + json.dumps(initial_data)
            + ";</script></html>"
        )
        response = HtmlResponse(
            url="https://ikman.lk/en/ad/example",
            body=body.encode("utf-8"),
            encoding="utf-8",
        )

        item = next(IkmanSpider().parse_listing(response))

        self.assertEqual(item["bedrooms_text"], "4")
        self.assertEqual(item["bathrooms_text"], "2")
        self.assertEqual(item["description"], "")

    def test_parse_listing_reads_structured_property_fields(self):
        ad = {
            "title": "House for sale",
            "description": "Property description",
            "properties": [
                {"key": "house_size", "value": "718.0 sqft"},
                {"key": "land_size", "value": "7.0 perches"},
                {"key": "item_type", "value": "Residential"},
                {"key": "bedrooms", "value": "2"},
                {"key": "bathrooms", "value": "1"},
            ],
            "money": {"amount": "Rs 56,000,000"},
            "location": {"name": "Wattala"},
            "area": {"name": "Gampaha"},
            "address": "Beach Road, Mabola, Wattala",
            "category": {"name": "Houses For Sale"},
            "timestamp": "7 days",
        }
        initial_data = {"adDetail": {"type": "Success", "data": {"ad": ad}}}
        body = (
            "<html><script>window.initialData = "
            + json.dumps(initial_data)
            + ";</script></html>"
        )
        response = HtmlResponse(
            url="https://ikman.lk/en/ad/example",
            body=body.encode("utf-8"),
            encoding="utf-8",
        )

        item = next(IkmanSpider().parse_listing(response, listing_type="house"))

        self.assertEqual(item["size_text"], "")
        self.assertEqual(item["house_size_text"], "718.0 sqft")
        self.assertEqual(item["land_size_text"], "7.0 perches")
        self.assertEqual(item["listing_type"], "house")
        self.assertEqual(item["locality_candidate"], "Mabola")
        self.assertEqual(item["description"], "")
        self.assertNotIn("address_text", item)
        self.assertIsNotNone(datetime.fromisoformat(item["scraped_at"]).tzinfo)
        self.assertEqual(item["type_text"], "Residential")
        self.assertEqual(item["bedrooms_text"], "2")
        self.assertEqual(item["bathrooms_text"], "1")
        self.assertEqual(item["price_text"], "Rs 56,000,000")
        self.assertEqual(item["location_text"], "Wattala , Gampaha")

    def test_parse_listing_extracts_labeled_size_and_locality_without_address(self):
        body = """
        <html>
          <div class="label--x">House size:</div>
          <div class="value--x">718.0 sqft</div>
          <div class="label--x">Land size:</div>
          <div class="value--x">7.0 perches</div>
          <div class="label--x">Address:</div>
          <div class="value--x">Beach Road, Mabola, Wattala</div>
        </html>
        """
        response = HtmlResponse(
            url="https://ikman.lk/en/ad/example",
            body=body.encode("utf-8"),
            encoding="utf-8",
        )

        item = next(IkmanSpider().parse_listing(response, listing_type="house"))

        self.assertEqual(item["house_size_text"], "718.0 sqft")
        self.assertEqual(item["land_size_text"], "7.0 perches")
        self.assertEqual(item["locality_candidate"], "Mabola")
        self.assertNotIn("address_text", item)

    def test_parse_listing_enforces_max_items(self):
        spider = IkmanSpider(max_items="1")
        responses = [
            HtmlResponse(
                url="https://ikman.lk/en/ad/example-" + str(index),
                body=b"<html></html>",
                encoding="utf-8",
            )
            for index in range(2)
        ]

        self.assertEqual(len(list(spider.parse_listing(responses[0]))), 1)
        self.assertEqual(list(spider.parse_listing(responses[1])), [])

    def test_max_items_must_be_positive(self):
        for value in ("0", "-1", "invalid"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    IkmanSpider(max_items=value)

    def test_listing_type_selects_a_single_category_url(self):
        land_spider = IkmanSpider(listing_type="land")
        house_spider = IkmanSpider(listing_type="house")

        self.assertEqual(len(land_spider.start_urls), 1)
        self.assertIn("/land-for-sale", land_spider.start_urls[0])
        self.assertEqual(len(house_spider.start_urls), 1)
        self.assertIn("/houses-for-sale", house_spider.start_urls[0])

    def test_listing_type_must_be_supported(self):
        with self.assertRaises(ValueError):
            IkmanSpider(listing_type="apartment")

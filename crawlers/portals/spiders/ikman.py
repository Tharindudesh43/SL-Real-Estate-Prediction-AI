# import scrapy


# class IkmanSpider(scrapy.Spider):
#     name = "ikman"
#     allowed_domains = ["ikman.lk"]
#     start_urls = ["https://ikman.lk"]

#     def parse(self, response):
#         pass

import json
import re
from datetime import datetime, timezone

import scrapy
from portals.items import RawListing


class IkmanSpider(scrapy.Spider):
    name = "ikman"
    allowed_domains = ["ikman.lk"]
    listing_urls = {
        "land": "https://ikman.lk/en/ads/wattala/land-for-sale",
        "house": "https://ikman.lk/en/ads/wattala/houses-for-sale",
    }

    def __init__(self, *args, max_items="20", listing_type="all", **kwargs):
        super().__init__(*args, **kwargs)
        self.listing_type = listing_type
        try:
            self.max_items = int(max_items)
        except (TypeError, ValueError) as exc:
            raise ValueError("max_items must be a positive integer") from exc
        if self.max_items < 1:
            raise ValueError("max_items must be a positive integer")
        if listing_type != "all" and listing_type not in self.listing_urls:
            raise ValueError("listing_type must be 'land', 'house', or 'all'")
        if listing_type == "all":
            self.start_urls = list(self.listing_urls.values())
        else:
            self.start_urls = [self.listing_urls[listing_type]]
        self.items_emitted = 0

    def parse(self, response):
        # 1) every listing link on the page  (VERIFY this selector)
        listing_type = self._listing_type_from_url(response.url)
        for href in response.css("a[href*='/en/ad/']::attr(href)").getall():
            yield response.follow(
                href,
                callback=self.parse_listing,
                cb_kwargs={"listing_type": listing_type},
            )

        # 2) next page  (VERIFY this selector)
        nxt = response.css("a[rel='next']::attr(href)").get()
        if nxt:
            yield response.follow(nxt, callback=self.parse)

    def parse_listing(self, response, listing_type=None):
        if self.items_emitted >= self.max_items:
            return

        ad = {}
        initial_data_script = response.xpath(
            "//script[contains(., 'window.initialData')]/text()"
        ).get()
        if initial_data_script:
            data_start = initial_data_script.find("=") + 1
            try:
                initial_data, _ = json.JSONDecoder().raw_decode(
                    initial_data_script[data_start:].lstrip()
                )
                ad_detail = initial_data.get("adDetail", {})
                ad_data = ad_detail.get("data", {}) if isinstance(ad_detail, dict) else {}
                ad = ad_data.get("ad", {}) if isinstance(ad_data, dict) else {}
            except json.JSONDecodeError:
                ad = {}

        properties = {}
        for prop in ad.get("properties", []):
            if not isinstance(prop, dict):
                continue
            key = prop.get("key") or prop.get("label")
            value = prop.get("value")
            if key and value is not None:
                properties[str(key).strip().lower().replace(" ", "_")] = str(value).strip()

        money = ad.get("money", {})
        money = money if isinstance(money, dict) else {}
        location = ad.get("location", {})
        location = location if isinstance(location, dict) else {}
        area = ad.get("area", {})
        area = area if isinstance(area, dict) else {}
        category = ad.get("category", {})
        category = category if isinstance(category, dict) else {}

        attrs = {}
        for label in response.css("div[class*='label--']"):
            key = " ".join(label.css("::text").getall()).strip().lower().rstrip(":")
            if key not in {
                "address",
                "house size",
                "land size",
                "size",
                "bedrooms",
                "bathrooms",
                "type",
                "property type",
            }:
                continue
            value = " ".join(
                text.strip()
                for text in label.xpath("following-sibling::div[1]//text()").getall()
                if text.strip()
            )
            if value:
                attrs[key] = value

        for row in response.css("[class*='details'] [class*='row']"):
            texts = [text.strip() for text in row.css("::text").getall() if text.strip()]
            if len(texts) >= 2:
                key = texts[0].lower().rstrip(":").strip()
                attrs.setdefault(key, " ".join(texts[1:]))

        land_size_text = properties.get("land_size") or attrs.get("land size", "")
        house_size_text = properties.get("house_size") or attrs.get("house size", "")
        generic_size_text = properties.get("size") or attrs.get("size", "")
        address = ad.get("address")
        if not isinstance(address, str):
            address = location.get("address")
        if not isinstance(address, str):
            address = attrs.get("address", "")

        item = RawListing()
        item["source"] = "ikman"
        item["url"] = response.url
        item["listing_type"] = listing_type or (
            self.listing_type if self.listing_type != "all" else ""
        )
        item["title"] = ad.get("title") or (response.css("h1::text").get() or "").strip()
        item["price_text"] = money.get("amount") or " ".join(
            response.css("div[class*='amount']::text").getall()
        ).strip()
        item["location_text"] = (
            " , ".join(value for value in (location.get("name"), area.get("name")) if value)
            or " ".join(response.css("[class*='location'] ::text").getall()).strip()
        )
        item["description"] = ""
        item["size_text"] = generic_size_text
        item["house_size_text"] = house_size_text
        item["land_size_text"] = land_size_text
        item["type_text"] = (
            properties.get("item_type")
            or properties.get("property_type")
            or properties.get("land_type")
            or attrs.get("type", "")
            or attrs.get("property type", "")
            or category.get("name", "")
        )
        description = ad.get("description") or " ".join(
            response.css("[class*='description'] ::text").getall()
        ).strip()
        item["bedrooms_text"] = (
            properties.get("bedrooms")
            or attrs.get("bedrooms", "")
            or self._description_count(description, "bedroom")
        )
        item["bathrooms_text"] = (
            properties.get("bathrooms")
            or attrs.get("bathrooms", "")
            or self._description_count(description, "bathroom")
        )
        item["posted_text"] = ad.get("timestamp") or (
            response.css("[class*='date']::text").get() or ""
        ).strip()
        item["scraped_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        item["locality_candidate"] = self._locality_candidate(address)
        self.items_emitted += 1
        yield item

    @staticmethod
    def _listing_type_from_url(url):
        if "/land-for-sale" in url:
            return "land"
        if "/houses-for-sale" in url:
            return "house"
        return ""

    @staticmethod
    def _locality_candidate(address):
        localities = ("Thelangapatha", "Hekitta", "Hendala", "Mabola")
        for locality in localities:
            if re.search(r"\b{}\b".format(re.escape(locality)), address or "", re.IGNORECASE):
                return locality
        return ""

    @staticmethod
    def _description_count(description, label):
        patterns = (
            rf"\b(\d+)\s+{label}s?\b",
            rf"\b{label}s?\s*[:\-]\s*(\d+)\b",
        )
        for pattern in patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                return match.group(1)
        return ""
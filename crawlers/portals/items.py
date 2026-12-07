# # Define here the models for your scraped items
# #
# # See documentation in:
# # https://docs.scrapy.org/en/latest/topics/items.html

# from dataclasses import dataclass


# @dataclass
# class PortalsItem:
#     # define the fields for your item here like:
#     # name: str | None = None
#     pass

import scrapy

class RawListing(scrapy.Item):
    source = scrapy.Field()
    url = scrapy.Field()
    listing_type = scrapy.Field()
    title = scrapy.Field()
    price_text = scrapy.Field()
    location_text = scrapy.Field()
    size_text = scrapy.Field()
    house_size_text = scrapy.Field()
    land_size_text = scrapy.Field()
    type_text = scrapy.Field()
    bedrooms_text = scrapy.Field()
    bathrooms_text = scrapy.Field()
    description = scrapy.Field()
    posted_text = scrapy.Field()
    scraped_at = scrapy.Field()
    locality_candidate = scrapy.Field()
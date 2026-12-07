# # Define your item pipelines here
# #
# # Don't forget to add your pipeline to the ITEM_PIPELINES setting
# # See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# # useful for handling different item types with a single interface
# from itemadapter import ItemAdapter


# class PortalsPipeline:
#     def process_item(self, item):
#         return item

import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

class PostgresRawPipeline:
    def open_spider(self, spider):
        self.conn = psycopg2.connect(
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
        )
        self.cur = self.conn.cursor()

    def process_item(self, item, spider):
        self.cur.execute("""
            INSERT INTO raw_listings
              (source, url, listing_type, title, price_text, location_text,
               size_text, house_size_text, land_size_text, type_text,
               bedrooms_text, bathrooms_text, description, posted_text,
               scraped_at, locality_candidate)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (url) DO NOTHING
        """, (item["source"], item["url"], item["listing_type"], item["title"],
              item["price_text"], item["location_text"], item["size_text"],
              item["house_size_text"], item["land_size_text"], item["type_text"],
              item["bedrooms_text"], item["bathrooms_text"],
              item["description"], item["posted_text"], item["scraped_at"],
              item["locality_candidate"]))
        self.conn.commit()
        return item

    def close_spider(self, spider):
        self.cur.close()
        self.conn.close()
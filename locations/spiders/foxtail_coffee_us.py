import json
import re
from typing import Any, Iterable
from urllib.parse import unquote, urlparse

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature

WARMUP = re.compile(r'<script[^>]*id="wix-warmup-data"[^>]*>(.*?)</script>', re.S)


class FoxtailCoffeeUSSpider(SitemapSpider):
    name = "foxtail_coffee_us"
    item_attributes = {"name": "Foxtail Coffee", "brand": "Foxtail Coffee", "brand_wikidata": "Q142407876"}
    allowed_domains = ["www.foxtailcoffee.com"]
    sitemap_urls = ["https://www.foxtailcoffee.com/robots.txt"]
    sitemap_follow = [r"dynamic-locations"]
    sitemap_rules = [(r"/locations/", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        record = self.page_record(response)
        if record["telephone"] == "TBA":
            return  # Location has not opened yet
        address = record["mapAddress"]
        street = address["streetAddress"]
        item = Feature()
        item["ref"] = record["_id"]
        item["branch"] = record["title"].removeprefix("Foxtail Coffee").strip("- ")
        item["housenumber"] = street["number"]
        item["street"] = street["name"]
        if street["apt"]:
            item["unit"] = street["apt"]
        item["city"] = address["city"]
        item["state"] = address["subdivision"]
        item["postcode"] = address["postalCode"]
        item["lat"] = address["location"]["latitude"]
        item["lon"] = address["location"]["longitude"]
        item["phone"] = record["telephone"]
        item["website"] = response.url
        apply_category(Categories.CAFE, item)
        item["extras"]["cuisine"] = "coffee_shop"
        yield item

    @staticmethod
    def page_record(response: Response) -> dict:
        warmup = json.loads(WARMUP.search(response.text).group(1))
        tables = warmup["appsWarmupData"]["dataBinding"]["dataStore"]["recordsByCollectionId"]
        path = unquote(urlparse(response.url).path)
        for table in tables.values():
            for record in table.values():
                if unquote(record.get("link-locations-title") or "") == path:
                    return record

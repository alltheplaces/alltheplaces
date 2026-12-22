import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class PitayaFRSpider(SitemapSpider, StructuredDataSpider):
    name = "pitaya_fr"
    item_attributes = {"brand": "Pitaya", "brand_wikidata": "Q114970230"}
    sitemap_urls = ["https://pitaya-thaistreetfood.com/sitemap-storelocator.xml"]
    sitemap_rules = [(r"/r/[^/]+$", "parse_sd")]
    wanted_types = ["Restaurant"]
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if not item.get("name"):
            return  # Empty placeholder page with no restaurant data
        item["branch"] = item.pop("name").removeprefix("Pitaya ")
        item["ref"] = item["website"] = response.url
        # The page's JSON-LD has no geo; the coordinates are in the embedded route data.
        if m := re.search(r'\\"latitude\\",(-?\d+\.\d+),\\"longitude\\",(-?\d+\.\d+)', response.text):
            item["lat"], item["lon"] = m.group(1), m.group(2)
        apply_category(Categories.FAST_FOOD, item)
        yield item

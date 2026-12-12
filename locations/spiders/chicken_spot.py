from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ChickenSpotSpider(SitemapSpider, StructuredDataSpider):
    name = "chicken_spot"
    item_attributes = {"brand": "Chicken Spot", "brand_wikidata": "Q133872934"}
    sitemap_urls = ["https://chickenspot.com/sitemap.xml"]
    sitemap_rules = [(r"^https://chickenspot\.com/restaurants/[^/]+/$", "parse_sd")]
    wanted_types = ["FastFoodRestaurant"]
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Chicken Spot").strip()
        yield item

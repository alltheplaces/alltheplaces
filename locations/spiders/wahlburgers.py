from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class WahlburgersSpider(SitemapSpider, StructuredDataSpider):
    name = "wahlburgers"
    item_attributes = {"brand": "Wahlburgers", "brand_wikidata": "Q17032457"}
    sitemap_urls = ["https://locations.wahlburgers.com/robots.txt"]
    sitemap_rules = [(r"/[^/]+/[^/]*/[^/]+/[^/]+/$", "parse_sd")]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("WAHLBURGERS ").split(" – ")[0]
        item["image"] = None
        item["extras"]["cuisine"] = "burger;bar_and_grill"

        apply_category(Categories.RESTAURANT, item)
        yield item

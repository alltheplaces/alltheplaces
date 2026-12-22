from typing import Any, Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class TacoTimeNorthwestUSSpider(SitemapSpider, StructuredDataSpider):
    name = "taco_time_northwest_us"
    item_attributes = {"brand_wikidata": "Q7673970"}
    sitemap_urls = ["https://tacotimenw.com/sitemap.xml"]
    sitemap_rules = [(r"/locations/[^/]+$", "parse")]
    wanted_types = ["Restaurant"]
    search_for_facebook = False
    search_for_twitter = False

    def sitemap_filter(self, entries: Iterable[dict[str, Any]]) -> Iterable[dict[str, Any]]:
        for entry in entries:
            if entry["loc"].startswith("https://tacotimenw.com/locations/") and entry["loc"].endswith("/menu"):
                entry["loc"] = entry["loc"].removesuffix("/menu")
                yield entry

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Taco Time NW — ")
        apply_category(Categories.FAST_FOOD, item)
        yield item

import re
from typing import Any

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class TheKickinCrabUSSpider(SitemapSpider, StructuredDataSpider):
    name = "the_kickin_crab_us"
    item_attributes = {"brand": "The Kickin' Crab", "brand_wikidata": "Q124366383"}
    sitemap_urls = ["https://thekickincrab.com/robots.txt"]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> None:
        if item.get("name"):
            item["branch"] = re.sub(r"^The Kickin['’] Crab ", "", item.pop("name"))
        apply_category(Categories.RESTAURANT, item)
        item["extras"]["cuisine"] = "seafood"
        yield item

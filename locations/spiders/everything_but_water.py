from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class EverythingButWaterSpider(SitemapSpider, StructuredDataSpider):
    name = "everything_but_water"
    item_attributes = {"brand": "Everything But Water", "brand_wikidata": "Q124069833"}
    sitemap_urls = ["https://www.everythingbutwater.com/robots.txt"]
    sitemap_rules = [(r"/store-[^/]+\.html$", "parse_sd")]
    wanted_types = ["ClothingStore"]
    requires_proxy = True

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if item["name"].startswith("Beach by Everything But Water - "):
            item["branch"] = item.pop("name").removeprefix("Beach by Everything But Water - ")
            item["name"] = "Beach by Everything But Water"
        elif item["name"].startswith("Everything But Water - "):
            item["branch"] = item.pop("name").removeprefix("Everything But Water - ")
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item

from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class GoldwagenSpider(SitemapSpider, StructuredDataSpider):
    name = "goldwagen"
    item_attributes = {"brand": "Goldwagen", "brand_wikidata": "Q129485065"}
    sitemap_urls = ["https://www.goldwagen.com/sitemap-store-locator.xml"]
    sitemap_rules = [("/store-locator/", "parse_sd")]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Goldwagen ")
        apply_category(Categories.SHOP_CAR_PARTS, item)
        yield item

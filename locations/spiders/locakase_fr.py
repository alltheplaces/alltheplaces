from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class LocakaseFRSpider(SitemapSpider, StructuredDataSpider):
    name = "locakase_fr"
    item_attributes = {"brand": "Locakase", "brand_wikidata": "Q141525976"}
    sitemap_urls = ["https://www.locakase.fr/sitemap.xml"]
    sitemap_rules = [(r"/garde-meuble-[^/]+/box-stockage-[^/]+$", "parse_sd")]
    wanted_types = ["SelfStorage"]
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = item["website"] = ld_data["url"]
        item["branch"] = item.pop("name")
        apply_category(Categories.SHOP_STORAGE_RENTAL, item)
        yield item

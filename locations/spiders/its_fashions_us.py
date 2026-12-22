from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ItsFashionsUSSpider(SitemapSpider, StructuredDataSpider):
    name = "its_fashions_us"
    item_attributes = {"brand": "It's Fashion", "brand_wikidata": "Q122762765"}
    sitemap_urls = ["https://stores.itsfashions.com/robots.txt"]
    sitemap_rules = [(r"\.com/\w\w/[-.\w]+/[-.\w]+$", "parse_sd")]
    wanted_types = ["ClothingStore"]
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item

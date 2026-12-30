from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class CubittsSpider(SitemapSpider, StructuredDataSpider):
    name = "cubitts"
    item_attributes = {"brand": "Cubitts", "brand_wikidata": "Q39045283"}
    sitemap_urls = ["https://cubitts.com/sitemap_articles_1.xml"]
    sitemap_rules = [(r"/blogs/stores/", "parse_sd")]
    wanted_types = ["Optician"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Cubitts ")
        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item

from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class SinclairUSSpider(SitemapSpider, StructuredDataSpider):
    name = "sinclair_us"
    item_attributes = {"brand": "Sinclair", "brand_wikidata": "Q1290900"}
    sitemap_urls = ["https://stations.sinclairoil.com/robots.txt"]
    sitemap_rules = [(r"\.com/\w\w/[^/]+/[^/]+$", "parse")]
    wanted_types = ["GasStation"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.FUEL_STATION, item)
        yield item

from typing import Iterable

from scrapy.http import TextResponse
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class CycleSpotJPSpider(CrawlSpider, StructuredDataSpider):
    name = "cycle_spot_jp"
    item_attributes = {"brand": "サイクルスポット", "brand_wikidata": "Q93620124"}
    allowed_domains = ["www.cyclespot.net"]
    start_urls = ["https://www.cyclespot.net/shops-list"]
    rules = [Rule(LinkExtractor(allow=r"/pages/store/[^/]+"), callback="parse_sd")]
    wanted_types = ["BikeStore"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.SHOP_BICYCLE, item)
        yield item

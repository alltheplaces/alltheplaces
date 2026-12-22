from typing import Any, Iterable

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MessinaSpider(CrawlSpider, StructuredDataSpider):
    name = "messina"
    item_attributes = {"brand": "Messina", "brand_wikidata": "Q120668671"}
    allowed_domains = ["gelatomessina.com"]
    start_urls = ["https://gelatomessina.com/pages/stores"]
    rules = [Rule(LinkExtractor(allow=r"/pages/stores/[^/]+$"), callback="parse_sd")]
    wanted_types = ["IceCreamShop"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Gelato Messina ")
        apply_category(Categories.ICE_CREAM, item)
        yield item

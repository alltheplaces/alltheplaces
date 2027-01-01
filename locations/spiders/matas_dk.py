from typing import Iterable

from scrapy.http import TextResponse
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MatasDKSpider(CrawlSpider, StructuredDataSpider):
    name = "matas_dk"
    item_attributes = {"brand": "Matas", "brand_wikidata": "Q6786143"}
    allowed_domains = ["www.matas.dk"]
    start_urls = ["https://www.matas.dk/find-butik"]
    rules = [Rule(LinkExtractor(allow=r"/find-butik/[^/]+$"), callback="parse_sd", follow=True)]
    wanted_types = ["HealthAndBeautyBusiness"]
    drop_attributes = {"name"}
    time_format = "%H:%M:%S"

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1]
        if item["phone"].startswith("00298"):
            item["country"] = "FO"
        # Only a rolling week is published, so holiday hours would pass as regular ones
        if '"holidayName":"' in response.text:
            item["opening_hours"] = None
        apply_category(Categories.SHOP_CHEMIST, item)
        yield item

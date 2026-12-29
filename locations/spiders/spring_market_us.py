from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storefrontgateway import StorefrontgatewaySpider


class SpringMarketUSSpider(StorefrontgatewaySpider):
    name = "spring_market_us"
    item_attributes = {"brand": "Spring Market"}
    start_urls = ["https://storefrontgateway.spring-market.com/api/stores"]

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

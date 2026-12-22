from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storefrontgateway import StorefrontgatewaySpider


class LundsAndByerlysSpider(StorefrontgatewaySpider):
    name = "lunds_and_byerlys"
    item_attributes = {"brand": "Lunds & Byerlys", "brand_wikidata": "Q19903424"}
    start_urls = [
        "https://storefrontgateway.lundsandbyerlys.com/api/stores",
    ]

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

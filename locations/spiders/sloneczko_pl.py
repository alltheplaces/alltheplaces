from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class SloneczkoPLSpider(WPStoreLocatorSpider):
    name = "sloneczko_pl"
    item_attributes = {"brand_wikidata": "Q113230439", "brand": "Słoneczko"}
    allowed_domains = [
        "sloneczko.zgora.pl",
    ]
    iseadgg_countries_list = ["PL"]
    search_radius = 24
    max_results = 50
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CONVENIENCE, item)
        yield item

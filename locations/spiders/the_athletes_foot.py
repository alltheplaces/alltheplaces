from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class TheAthletesFootSpider(WPStoreLocatorSpider):
    name = "the_athletes_foot"
    item_attributes = {"brand_wikidata": "Q7714792", "brand": "The Athlete's Foot"}
    allowed_domains = [
        "www.theathletesfoot.com",
    ]
    searchable_points_files = ["earth_centroids_iseadgg_346km_radius.csv"]
    search_radius = 200
    max_results = 50
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SHOES, item)
        yield item

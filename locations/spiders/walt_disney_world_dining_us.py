from typing import Any, Iterable

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT

TABLE_SERVICE_FACETS = {"Casual Dining", "Fine/Signature Dining", "Buffet", "Character Dining"}
QUICK_SERVICE_FACETS = {"Quick Service Restaurant", "Quick Service Kiosk", "Food Court"}


class WaltDisneyWorldDiningUSSpider(CrawlSpider, StructuredDataSpider):
    name = "walt_disney_world_dining_us"
    item_attributes = {"operator": "Walt Disney World", "operator_wikidata": "Q206859"}
    start_urls = ["https://disneyworld.disney.go.com/dining/"]
    wanted_types = ["Restaurant", "FoodEstablishment"]
    # The site does not respond to the default Scrapy user agent
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}
    rules = [Rule(LinkExtractor(allow=r"/dining/(?:[\w-]+/)?([\w-]+)/$"), callback="parse_sd")]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        # The source only publishes date-specific hours (validFrom/validThrough covering the
        # current week), not a recurring weekly schedule, so they are not emitted.
        item["opening_hours"] = None

        # Dining-type signals are mixed into the servesCuisine facet list
        facets = {facet.strip() for facet in ld_data.get("servesCuisine", "").split(",")}
        if "Pool Bar" in facets or (
            "Bar-Lounge" in facets and not facets & TABLE_SERVICE_FACETS and not facets & QUICK_SERVICE_FACETS
        ):
            apply_category(Categories.BAR, item)
        elif (
            facets & {"Bakery", "Quick Service - Coffee"}
            and not facets & TABLE_SERVICE_FACETS
            and not facets & {"Quick Service Restaurant", "Food Court"}
        ):
            apply_category(Categories.CAFE, item)
        elif facets & QUICK_SERVICE_FACETS:
            apply_category(Categories.FAST_FOOD, item)
        else:
            apply_category(Categories.RESTAURANT, item)
        yield item

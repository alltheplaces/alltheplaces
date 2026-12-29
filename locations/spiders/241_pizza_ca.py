from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.momentfeed import MomentFeedSpider


class TwohundredfortyonePizzaCASpider(MomentFeedSpider):
    name = "241_pizza_ca"
    item_attributes = {"brand": "241 Pizza", "brand_wikidata": "Q4631768"}
    api_key = "NMDTFZFIIJHWAFSC"

    def parse_item(self, item: Feature, feature: dict, store_info: dict):
        item.pop("email", None)
        apply_category(Categories.FAST_FOOD, item)
        yield item

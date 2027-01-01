from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.momentfeed import MomentFeedSpider


class NewOrleansPizzaCASpider(MomentFeedSpider):
    name = "new_orleans_pizza_ca"
    item_attributes = {"brand": "New Orleans Pizza", "brand_wikidata": "Q133249464"}
    api_key = "JLNXUBEESBIDZTSU"

    def parse_item(self, item: Feature, feature: dict, store_info: dict):
        item.pop("email", None)
        apply_category(Categories.FAST_FOOD, item)
        yield item

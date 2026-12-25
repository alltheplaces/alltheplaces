from unidecode import unidecode

from locations.categories import Categories, apply_category
from locations.storefinders.amrest_eu import AmrestEUSpider


class PizzaHutHUSpider(AmrestEUSpider):
    name = "pizza_hut_hu"
    item_attributes = {"name": "Pizza Hut", "brand": "Pizza Hut", "brand_wikidata": "Q191615"}
    api_brand_key = "PH"
    api_brand_country_key = "PH_HU"
    api_source = "WEB"
    api_auth_source = "WEB_PH"
    api_channel = "TAKEAWAY"

    def post_process_item(self, item, response, location):
        item["branch"] = item.pop("name").removeprefix("Pizza Hut ")
        item["website"] = (
            "https://pizzahut.hu/en/restaurants/"
            + item["ref"]
            + "-"
            + unidecode(location["name"]).lower().replace(" ", "-")
        )
        apply_category(Categories.FAST_FOOD, item)
        yield item

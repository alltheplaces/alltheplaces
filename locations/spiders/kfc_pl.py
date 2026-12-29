from unidecode import unidecode

from locations.categories import Categories, apply_category
from locations.spiders.kfc_us import KFC_SHARED_ATTRIBUTES
from locations.storefinders.amrest_eu import AmrestEUSpider


class KfcPLSpider(AmrestEUSpider):
    name = "kfc_pl"
    item_attributes = KFC_SHARED_ATTRIBUTES
    api_brand_key = "KFC"
    api_brand_country_key = "KFC_PL"
    api_source = "WEB"
    api_auth_source = "WEB_KFC"

    def post_process_item(self, item, response, location):
        item["branch"] = item.pop("name").removeprefix("KFC ")
        item["website"] = (
            "https://kfc.pl/en/restaurants/"
            + unidecode(location["name"]).lower().replace(" - ", "-").replace(" ", "-")
            + "-"
            + item["ref"]
        )
        apply_category(Categories.FAST_FOOD, item)
        yield item

from typing import Iterable

import reverse_geocoder

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.woosmap import WoosmapSpider


class CarterCashSpider(WoosmapSpider):
    name = "carter_cash"
    item_attributes = {"brand": "Carter-Cash", "brand_wikidata": "Q141690954"}

    key = "woos-23ece6bb-46e6-3ddd-ac2f-10533960565b"
    origin = "https://www.carter-cash.com"

    def parse_item(self, item: Feature, feature: dict) -> Iterable[Feature]:
        properties = feature["properties"]
        if properties["user_properties"]["state"] != "open":
            return
        lon, lat = feature["geometry"]["coordinates"]
        # Drop test entries whose point contradicts the claimed country
        if (
            reverse_geocoder.get((lat, lon), mode=1, verbose=False)["cc"].lower()
            != properties["address"]["country_code"].lower()
        ):
            return
        item["branch"] = item.pop("name")
        apply_category(Categories.SHOP_CAR_PARTS, item)
        yield item

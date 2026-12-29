from typing import Any, Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.yext import YextSpider


class EnmarketUSSpider(YextSpider):
    name = "enmarket_us"
    item_attributes = {"brand": "Enmarket", "brand_wikidata": "Q113207779"}
    api_key = "6969ef74f8829e87a95e0d840a09a4d0"
    drop_attributes = {"image", "twitter"}

    def parse_item(self, item: Feature, location: dict, **kwargs: Any) -> Iterable[Feature]:
        item["branch"] = location["c_appStoreName"]
        if item["name"] == "Enmarket":
            item.pop("name")
        item["extras"].pop("contact:instagram", None)
        if google_place_id := location.get("googlePlaceId"):
            item["extras"]["ref:google:place_id"] = google_place_id
        apply_category(Categories.SHOP_CONVENIENCE, item)
        yield item

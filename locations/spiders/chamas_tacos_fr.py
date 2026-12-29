from typing import Iterable

from scrapy.http import Response

from locations.categories import Extras, apply_yes_no
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class ChamasTacosFRSpider(JSONBlobSpider):
    name = "chamas_tacos_fr"
    item_attributes = {"brand": "Chamas Tacos", "brand_wikidata": "Q127411207"}
    allowed_domains = ["chamas-tacos.com"]
    start_urls = ["https://chamas-tacos.com/api/restaurants"]
    locations_key = "restaurants"

    def pre_process_data(self, feature: dict) -> None:
        feature["street_address"] = feature.pop("address")
        feature["postcode"] = feature.pop("zip_code", None)

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature.get("status") != "published":
            return
        item["ref"] = feature["id"]
        item["branch"] = item.pop("name", None)
        item["website"] = f"https://chamas-tacos.com/restaurants/{feature['slug']}"
        apply_yes_no(Extras.INDOOR_SEATING, item, "dine_in" in feature["services"])
        apply_yes_no(Extras.TAKEAWAY, item, "takeaway" in feature["services"], apply_positive_only=False)
        apply_yes_no(Extras.DELIVERY, item, "delivery" in feature["services"])

        if hours := feature.get("hours"):
            item["opening_hours"] = OpeningHours()
            for period in hours:
                if period["is_closed"]:
                    continue
                day = period["day"].title()
                item["opening_hours"].add_range(day, period["open_time"], period["close_time"])
                if period["open_time2"] and period["close_time2"]:
                    item["opening_hours"].add_range(day, period["open_time2"], period["close_time2"])
        yield item

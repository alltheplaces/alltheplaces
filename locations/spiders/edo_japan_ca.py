from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

DAYS_LOWER = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


class EdoJapanCASpider(JSONBlobSpider):
    name = "edo_japan_ca"
    item_attributes = {"brand": "Edo Japan", "brand_wikidata": "Q17492665"}
    start_urls = ["https://www.edojapan.com/api/data/locations-data?all=true&scoped=false"]
    locations_key = "locations"
    name_is_branch = True

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["locationStatus"] != "Open":
            return
        item["ref"] = str(feature["locationNumber"])
        item["street_address"] = item.pop("addr_full")
        item["facebook"] = feature.get("socialFacebookUrl")
        item["website"] = None
        oh = OpeningHours()
        for day, day_name in zip(DAYS, DAYS_LOWER):
            if hours := feature[f"{day_name}Hours"]:
                oh.add_range(day, *hours.split(" - "), time_format="%H:%M")
            else:
                oh.set_closed(day)
        item["opening_hours"] = oh
        apply_category(Categories.FAST_FOOD, item)
        apply_yes_no(Extras.DELIVERY, item, feature["delivery"], False)
        apply_yes_no(Extras.TAKEAWAY, item, feature["takeOut"], False)
        apply_yes_no(Extras.INDOOR_SEATING, item, feature["dineIn"], False)
        yield item

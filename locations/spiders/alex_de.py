import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class AlexDESpider(JSONBlobSpider):
    name = "alex_de"
    item_attributes = {"brand": "ALEX", "brand_wikidata": "Q18018122"}
    start_urls = ["https://api.mabg.de/basedata/locations/"]
    name_is_branch = True

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["type"] != "Dein ALEX":
            return
        item["branch"] = item["branch"].removeprefix("ALEX ")
        if match := re.search(r"!3d(-?[\d.]+)!4d(-?[\d.]+)", feature["googleMapsLink"]):
            item["lat"], item["lon"] = match.groups()
        oh = OpeningHours()
        for day in feature["openingTimes"]["days"]:
            if not day["isOpen"]:
                oh.set_closed(sanitise_day(day["name"]))
                continue
            oh.add_range(sanitise_day(day["name"]), day["from"], day["to"])
        item["opening_hours"] = oh
        breakfast = feature.get("breakfastTimes") or {}
        apply_yes_no(Extras.BREAKFAST, item, any(day["isOpen"] for day in breakfast.get("days", [])))
        apply_category(Categories.RESTAURANT, item)
        yield item

from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FROM_SUNDAY, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class YogenFruzCASpider(JSONBlobSpider):
    name = "yogen_fruz_ca"
    item_attributes = {"brand": "Yogen Früz", "brand_wikidata": "Q8054358"}
    start_urls = ["https://yogenfruz.com/locations/getall"]
    locations_key = "result_km"

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        item["branch"] = location["place"]

        item["lat"] = location["geo_lat"]
        item["lon"] = location["geo_lon"]

        parts = location["address"].removesuffix(", Canada").split(", ")
        item["street_address"] = ", ".join(parts[:-2])
        item["city"] = parts[-2]
        state_postcode = parts[-1].split(" ")
        item["state"] = " ".join(state_postcode[:-2])
        item["postcode"] = " ".join(state_postcode[-2:])

        oh = OpeningHours()
        for i, day in enumerate(DAYS_FROM_SUNDAY):
            if location[f"w{i}"] == "Closed":
                oh.set_closed(day)
            else:
                open_time, close_time = location[f"w{i}"].split(" – ")
                oh.add_range(day, open_time, close_time, time_format=["%I:%M%p", "%I%p"])
        item["opening_hours"] = oh

        item["extras"]["cuisine"] = "frozen_yogurt"
        apply_category(Categories.ICE_CREAM, item)
        yield item

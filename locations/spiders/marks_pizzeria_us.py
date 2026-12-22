from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class MarksPizzeriaUSSpider(JSONBlobSpider):
    name = "marks_pizzeria_us"
    item_attributes = {"brand": "Mark's Pizzeria", "brand_wikidata": "Q132736386"}
    allowed_domains = ["www.markspizzeria.com"]
    start_urls = ["https://www.markspizzeria.com/assets/json/locations.json"]
    locations_key = "done"
    name_is_branch = True

    def pre_process_data(self, location: dict, **kwargs):
        location["street_address"] = location.pop("address")

    def post_process_item(self, item: Feature, response: TextResponse, location: dict, **kwargs) -> Iterable[Feature]:
        item["website"] = f"https://www.markspizzeria.com/locations/{location['slug']}"

        oh = OpeningHours()
        for line in location["hours"].split("<br />"):
            day, times = line.split(": ", 1)
            open_time, close_time = times.split(" - ")
            oh.add_range(sanitise_day(day), open_time, close_time, time_format=["%I:%M%p", "%I%p"])
        item["opening_hours"] = oh

        apply_category(Categories.RESTAURANT, item)
        item["extras"]["cuisine"] = "pizza"
        yield item

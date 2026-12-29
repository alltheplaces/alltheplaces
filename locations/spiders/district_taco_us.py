from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class DistrictTacoUSSpider(JSONBlobSpider):
    name = "district_taco_us"
    item_attributes = {"brand": "District Taco", "brand_wikidata": "Q26237090"}
    start_urls = ["https://api-io.districttaco.io/v1/listings/locations"]
    name_is_branch = True

    def post_process_item(self, item: Feature, response: TextResponse, location: dict, **kwargs) -> Iterable[Feature]:
        item["street_address"] = item.pop("addr_full")
        item["opening_hours"] = OpeningHours()
        for day in DAYS_FULL:
            if location[day]:
                item["opening_hours"].add_range(day, *location[day].split(" - "), time_format="%I:%M %p")
        apply_category(Categories.FAST_FOOD, item)
        yield item

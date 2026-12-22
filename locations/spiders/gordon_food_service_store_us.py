from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class GordonFoodServiceStoreUSSpider(JSONBlobSpider):
    name = "gordon_food_service_store_us"
    item_attributes = {"brand": "Gordon Food Service Store", "brand_wikidata": "Q134734340"}
    start_urls = ["https://gfsstore.com/wp-json/gfs/v1/location/locations"]
    name_is_branch = True

    def pre_process_data(self, feature: dict) -> None:
        feature["address"]["street_address"] = merge_address_lines(
            [feature["address"]["address_1"], feature["address"]["address_2"]]
        )

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        oh = OpeningHours()
        for rule in location["hours"]:
            days = DAYS[DAYS.index(sanitise_day(rule["start"])) : DAYS.index(sanitise_day(rule["end"])) + 1]
            oh.add_days_range(days, rule["open"], rule["close"], time_format="%I:%M%p")
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

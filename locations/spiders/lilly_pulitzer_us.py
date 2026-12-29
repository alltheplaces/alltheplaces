from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class LillyPulitzerUSSpider(JSONBlobSpider):
    name = "lilly_pulitzer_us"
    item_attributes = {"brand": "Lilly Pulitzer", "brand_wikidata": "Q130380631"}
    start_urls = [
        "https://www.lillypulitzer.com/on/demandware.store/Sites-lillypulitzer-sfra-Site/default/Stores-FindStores?latitude=39.527596&longitude=-99.141968&radius=5000"
    ]
    locations_key = "stores"
    name_is_branch = True
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        if location["address2"]:
            item["street_address"] = merge_address_lines([location["address1"], location["address2"]])

        oh = OpeningHours()
        for day, day_name in zip(DAYS, DAYS_FULL):
            hours = location[f"{day_name.lower()}Hours"]
            if hours == "Closed":
                oh.set_closed(day)
            else:
                open_time, close_time = hours.split(" - ")
                oh.add_range(day, open_time, close_time, time_format="%I:%M%p")
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_CLOTHES, item)
        yield item

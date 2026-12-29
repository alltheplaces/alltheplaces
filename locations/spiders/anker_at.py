from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS_DE, OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class AnkerATSpider(JSONBlobSpider):
    name = "anker_at"
    item_attributes = {"brand": "Anker", "brand_wikidata": "Q557116"}
    start_urls = ["https://www.ankerbrot.at/io/?io=get_filialen"]

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        street = item.pop("street")
        if location["custom_address"]:
            item["street_address"] = location["custom_address"]
        else:
            item["street_address"] = f"{street} {location['street_nr']}"

        oh = OpeningHours()
        for key in ["mo", "di", "mi", "do", "fr", "sa", "so"]:
            day = sanitise_day(key, DAYS_DE)
            if location[key]:
                open_time, close_time = location[key].split("-")
                oh.add_range(day, open_time, close_time)
            else:
                oh.set_closed(day)
        item["opening_hours"] = oh

        apply_yes_no(Extras.OUTDOOR_SEATING, item, location["schanigarten"] == 1)
        apply_yes_no(Extras.WIFI, item, location["wifi"] == 1)
        apply_yes_no(Extras.WHEELCHAIR, item, location["barrierefrei"] == 1)
        apply_yes_no(Extras.BREAKFAST, item, location["hasPremiumBreakfast"] == 1)
        apply_category(Categories.SHOP_BAKERY, item)
        yield item

from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class FroizSpider(JSONBlobSpider):
    name = "froiz"
    item_attributes = {"brand": "Froiz", "brand_wikidata": "Q17070775"}
    requires_proxy = True
    start_urls = ["https://localizador.froiz.com/api/stores"]
    locations_key = "hydra:member"

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        if location.get("openingHourMorning"):
            oh = OpeningHours()
            for day in DAYS[:-1]:
                oh.add_range(day, location["openingHourMorning"], location["closingHourMorning"])
                if location["openingHourAfternoon"] != "00:00":
                    oh.add_range(day, location["openingHourAfternoon"], location["closingHourAfternoon"])
            if location["isOpenOnSunday"]:
                oh.add_range("Su", location["openingHourSundayMorning"], location["closingHourSundayMorning"])
                if location["openingHourSundayAfternoon"] != "00:00":
                    oh.add_range("Su", location["openingHourSundayAfternoon"], location["closingHourSundayAfternoon"])
            else:
                oh.set_closed("Su")
            item["opening_hours"] = oh

        apply_category(Categories.SHOP_SUPERMARKET, item)

        yield item

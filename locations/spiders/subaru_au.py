from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

DEPARTMENTS = {
    "Vehicle Sales": Categories.SHOP_CAR,
    "Service": Categories.SHOP_CAR_REPAIR,
    "Parts and Accessories": Categories.SHOP_CAR_PARTS,
}


class SubaruAUSpider(JSONBlobSpider):
    name = "subaru_au"
    item_attributes = {"brand": "Subaru", "brand_wikidata": "Q172741"}
    start_urls = ["https://www.subaru.com.au/api/dealers"]

    def parse_feature_array(self, response: TextResponse, feature_array: list) -> Iterable[Feature]:
        for dealer in feature_array:
            for department in dealer["dealerDetails"]:
                if department["departmentName"] not in DEPARTMENTS:
                    continue
                item = DictParser.parse(department)
                item["lat"] = department["geoLatitude"]
                item["lon"] = department["geoLongitude"]
                item["street_address"] = item.pop("addr_full")
                item["city"] = department["suburb"].title()
                item["state"] = dealer["state"]
                item["name"] = dealer["name"]
                apply_category(DEPARTMENTS[department["departmentName"]], item)

                item["opening_hours"] = OpeningHours()
                for days, open_key, close_key in (
                    (DAYS_WEEKDAY, "monFriOpen", "monFriClose"),
                    (["Sa"], "satOpen", "satClose"),
                    (["Su"], "sunOpen", "sunClose"),
                ):
                    if department[open_key].upper() == "CLOSED":
                        item["opening_hours"].set_closed(days)
                    elif ":" in department[open_key]:
                        item["opening_hours"].add_days_range(days, department[open_key], department[close_key])

                yield item

import json
from typing import Any, Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


def decode_email(s):
    s = bytes.fromhex(s)
    return "".join(chr(c ^ s[0]) for c in s[1:])


class OutdoorSupplyHardwareUSSpider(JSONBlobSpider):
    name = "outdoor_supply_hardware_us"
    item_attributes = {"brand": "Outdoor Supply Hardware", "brand_wikidata": "Q119104427"}
    start_urls = ["https://www.outdoorsupplyhardware.com/locations"]
    requires_proxy = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        payload = json.loads(response.xpath('//script[@id="__NUXT_DATA__"]/text()').get())
        store_keys = {"addressLineOne", "city", "coordinates", "posId"}
        return [
            self.resolve(payload, index)
            for index, node in enumerate(payload)
            if isinstance(node, dict) and store_keys <= node.keys()
        ]

    def resolve(self, payload: list, index: Any, seen: tuple[int, ...] = ()) -> Any:
        if not isinstance(index, int) or not (0 <= index < len(payload)) or index in seen:
            return None if isinstance(index, int) else index
        node = payload[index]
        seen = seen + (index,)
        if isinstance(node, dict):
            return {key: self.resolve(payload, child, seen) for key, child in node.items()}
        if isinstance(node, list):
            return [self.resolve(payload, child, seen) for child in node]
        return node

    def pre_process_data(self, location: dict) -> None:
        location["ref"] = location.pop("posId")
        location["street_address"] = location.pop("addressLineOne")

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        item["branch"] = location["label"]
        item["lat"] = location["coordinates"]["latitude"]
        item["lon"] = location["coordinates"]["longitude"]

        item["opening_hours"] = OpeningHours()
        for rule in location["openingHours"]:
            item["opening_hours"].add_range(rule["weekDay"], rule["open"], rule["close"], "%I:%M %p")

        apply_category(Categories.SHOP_HARDWARE, item)
        yield item

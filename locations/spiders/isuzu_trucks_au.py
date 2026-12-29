from typing import Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.spiders.isuzu_jp import ISUZU_SHARED_ATTRIBUTES


class IsuzuTrucksAUSpider(JSONBlobSpider):
    name = "isuzu_trucks_au"
    item_attributes = ISUZU_SHARED_ATTRIBUTES
    start_urls = ["https://www.isuzu.com.au/find-a-dealer/"]
    DEPARTMENTS = [
        ("Sales", "Sales", Categories.SHOP_TRUCK),
        ("Service", "Service & Parts", Categories.SHOP_TRUCK_REPAIR),
        ("Parts", "Service & Parts", Categories.SHOP_TRUCK_PARTS),
    ]

    def extract_json(self, response: TextResponse) -> list[dict]:
        states = chompjs.parse_js_object(response.xpath('//script[contains(text(), "var dealerData")]/text()').get())
        return [
            {key.removeprefix("Location"): value for key, value in dealer.items()}
            for state in states
            for dealer in state["Dealers"]
        ]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["street_address"], item["city"], state_postcode = item.pop("addr_full").rsplit(", ", 2)
        item["state"], postcode = state_postcode.split()
        item["postcode"] = postcode.zfill(4)
        item["phone"] = feature["MainContactNumber"]
        departments = {department["Title"]: department for department in feature["WorkingHours"]}
        for title, service, category in self.DEPARTMENTS:
            if service not in feature["Services"].split(","):
                continue
            department_item = item.deepcopy()
            department_item["ref"] = f'{item["ref"]}-{title}'
            apply_category(category, department_item)
            if department := departments.get(title):
                department_item["phone"] = department["Phone"] or item["phone"]
                department_item["email"] = department["Email"] or item["email"]
                department_item["opening_hours"] = OpeningHours()
                for rule in department["WorkingHours"]:
                    department_item["opening_hours"].add_ranges_from_string(f'{rule["Day"]} {rule["Hours"]}')
            yield department_item

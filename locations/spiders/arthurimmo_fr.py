import re

import chompjs

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FROM_SUNDAY, OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class ArthurimmoFRSpider(JSONBlobSpider):
    name = "arthurimmo_fr"
    item_attributes = {"brand": "Arthurimmo.com"}
    start_urls = ["https://www.arthurimmo.com/agences,liste.htm"]

    def extract_json(self, response):
        js_blob = response.xpath("//script[contains(text(), \"window['tenant']\")]/text()").get()
        return chompjs.parse_js_object(js_blob.split("=", 1)[1])["agencies"]

    def post_process_item(self, item, response, location):
        item["street_address"] = item.pop("addr_full", None)
        item["lat"] = location["position"]["coordinates"][1]
        item["lon"] = location["position"]["coordinates"][0]
        item["website"] = location.get("homepage")
        item["email"] = location["emails"][0] if location.get("emails") else None
        oh = OpeningHours()
        for part in (location.get("opening_hours") or "").split(","):
            m = re.fullmatch(r"(\d):(\d{2}):(\d{2}):(\d{2}):(\d{2})", part)
            if not m:
                continue
            day = DAYS_FROM_SUNDAY[int(m.group(1)) - 1]
            start, end = f"{m.group(2)}:{m.group(3)}", f"{m.group(4)}:{m.group(5)}"
            if start == end:
                oh.set_closed(day)
            else:
                oh.add_range(day, start, end)
        item["opening_hours"] = oh
        apply_category(Categories.OFFICE_ESTATE_AGENT, item)
        yield item

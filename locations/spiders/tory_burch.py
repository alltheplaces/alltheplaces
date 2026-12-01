import json
import re
from datetime import datetime
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature, set_closed
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines
from locations.user_agents import BROWSER_DEFAULT


class ToryBurchSpider(JSONBlobSpider):
    name = "tory_burch"
    item_attributes = {"brand": "Tory Burch", "brand_wikidata": "Q19988222"}
    start_urls = ["https://www.toryburch.com/en-us/store-locator/all-stores/"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        payload = "".join(
            json.loads(chunk)
            for chunk in re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', response.text)
        )
        return json.JSONDecoder().raw_decode(payload, payload.find("[", payload.find('"storeLocator":{"stores":')))[0]

    def post_process_item(self, item: Feature, response: TextResponse, store: dict) -> Iterable[Feature]:
        item["lat"] = store["coordinate"]["latitude"]
        item["lon"] = store["coordinate"]["longitude"]
        item["branch"] = re.sub(r" - reopen from .*$", "", item["branch"].removeprefix("Tory Burch "))
        if match := re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日に閉店しました-(.+)", item["branch"]):
            item["branch"] = match.group(4)
            set_closed(item, datetime(int(match.group(1)), int(match.group(2)), int(match.group(3))))
        item["street_address"] = merge_address_lines(
            [store["address"].get("line1"), store["address"].get("line2"), store["address"].get("sublocality")]
        )

        if store["hours"]:
            oh = OpeningHours()
            for entry in store["hours"]:
                day = sanitise_day(entry["weekDay"])
                if entry.get("isClosed"):
                    oh.set_closed(day)
                else:
                    for interval in entry["openIntervals"]:
                        end = "23:59" if interval["start"] == interval["end"] == "00:00" else interval["end"]
                        oh.add_range(day, interval["start"], end)
            item["opening_hours"] = oh

        apply_category(Categories.SHOP_CLOTHES, item)
        yield item

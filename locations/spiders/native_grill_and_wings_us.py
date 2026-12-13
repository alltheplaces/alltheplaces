import re
from typing import Any, Iterable

import chompjs
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.user_agents import BROWSER_DEFAULT


class NativeGrillAndWingsUSSpider(JSONBlobSpider):
    name = "native_grill_and_wings_us"
    item_attributes = {"brand": "Native Grill & Wings", "brand_wikidata": "Q69599983"}
    start_urls = ["https://nativegrillandwings.com/locations/"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def extract_json(self, response: Response) -> list[dict]:
        return chompjs.parse_js_object(re.search(r"mapLocations\s*=\s*(\[.*?\]);", response.text, re.DOTALL).group(1))

    def post_process_item(self, item: Feature, response: Response, feature: dict, **kwargs: Any) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("NGW").strip(" -–")
        item["website"] = feature.get("url")

        item["opening_hours"] = OpeningHours()
        for rule in feature.get("business_hours", []):
            if rule.get("closed"):
                item["opening_hours"].set_closed(rule["day"])
            else:
                item["opening_hours"].add_range(rule["day"], rule["open"], rule["close"], time_format="%I:%M %p")

        apply_category(Categories.RESTAURANT, item)

        yield item

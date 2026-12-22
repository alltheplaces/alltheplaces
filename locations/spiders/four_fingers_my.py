import html
import re
from typing import Iterable

from scrapy import Selector
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class FourFingersMYSpider(WPStoreLocatorSpider):
    name = "four_fingers_my"
    item_attributes = {"brand": "4Fingers Crispy Chicken", "brand_wikidata": "Q23043391"}
    allowed_domains = ["www.4fingers.com.my"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        for feature in response.json()["store_data"]:
            item = DictParser.parse(feature)
            item.pop("addr_full", None)
            item["street_address"] = merge_address_lines([feature.get("address"), feature.get("address2")])
            item["branch"] = html.unescape(feature["store"])
            if not item.get("state"):
                item["state"] = feature["term"].removesuffix(",")
            hours_raw = " ".join(Selector(text=feature["short_content"]).xpath("//text()").getall())
            if hours_raw:
                if not re.search(r"monday|tuesday|wednesday|thursday|friday|saturday|sunday", hours_raw, re.I):
                    hours_raw = f"Mo-Su {hours_raw}"
                oh = OpeningHours()
                oh.add_ranges_from_string(hours_raw)
                item["opening_hours"] = oh
            apply_category(Categories.FAST_FOOD, item)
            yield item

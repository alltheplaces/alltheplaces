import json
import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class GenKoreanBbqUSSpider(Spider):
    name = "gen_korean_bbq_us"
    item_attributes = {"brand": "Gen Korean BBQ", "brand_wikidata": "Q124294849"}
    start_urls = ["https://genkoreanbbq.com/locations"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for store in json.loads(re.search(r"var L=(\[.*?\]),TOGO=", response.text, re.DOTALL).group(1)):
            item = Feature()
            item["ref"] = store["s"]
            item["branch"] = store["n"].removeprefix("GEN ")
            item["street_address"], item["city"], state_postcode = store["a"].rsplit(", ", 2)
            item["state"], item["postcode"] = state_postcode.split()
            item["phone"] = store["p"]
            item["lat"] = store["la"]
            item["lon"] = store["ln"]

            oh = OpeningHours()
            for day, hours in zip(DAYS, store["h"]):
                if "–" in hours:
                    open_time, close_time = hours.split("–")
                    oh.add_range(day, open_time, close_time, time_format=["%I:%M%p", "%I%p"])
            item["opening_hours"] = oh

            apply_category(Categories.RESTAURANT, item)
            item["extras"]["cuisine"] = "korean;barbecue"

            yield item

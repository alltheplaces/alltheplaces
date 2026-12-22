from typing import Any, AsyncIterator

import chompjs
from scrapy import Spider
from scrapy.http import Request, Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS_FULL, OpeningHours
from locations.react_server_components import parse_rsc

INJOY_LABELS = ["INJOY XPRESS", "INJOY GYM AND SWIM", "INJOYmed", "INJOY"]


class InjoyATDESpider(Spider):
    name = "injoy_at_de"
    item_attributes = {"brand": "INJOY Fitness", "brand_wikidata": "Q1663622"}
    skip_auto_cc_spider_name = True
    skip_auto_cc_domain = True

    async def start(self) -> AsyncIterator[Request]:
        yield Request("https://www.injoy.de/fitnessstudios")

    def parse(self, response: Response, **kwargs: Any) -> Any:
        scripts = response.xpath('//*[contains(text(),"openingTimes")]/text()').getall()
        rsc = "".join(chompjs.parse_js_object(script)[1] for script in scripts)
        for location in DictParser.get_nested_key(dict(parse_rsc(rsc.encode())), "studios"):
            item = DictParser.parse(location)
            item["ref"] = location["_id"]
            item["street_address"] = item.pop("street")

            for label in INJOY_LABELS:
                if label in location["title"]:
                    item["name"] = label
                    item["branch"] = location["title"].split(label, 1)[1].strip()
                    break

            if page := location.get("externalStudiodetailpage"):
                item["website"] = page
            elif pages := location["linkedFrom"]["pageCollection"]["items"]:
                slug = pages[0]["slug"]
                item["website"] = (
                    f"https://www.injoy.{slug}" if slug.startswith("at/") else f"https://www.injoy.de/{slug}"
                )

            item["opening_hours"] = self.parse_opening_hours(location["openingHours"])

            apply_category(Categories.GYM, item)
            apply_yes_no(Extras.SWIMMING_POOL, item, location["type"] == "gym&swim")

            yield item

    @staticmethod
    def parse_opening_hours(times: dict) -> OpeningHours:
        oh = OpeningHours()
        for day in DAYS_FULL:
            opens = (times.get(f"openingTimes{day}Open") or "").split(",")
            closes = (times.get(f"openingTimes{day}Close") or "").split(",")
            for open_time, close_time in zip(opens, closes):
                if open_time and close_time:
                    oh.add_range(day, open_time.strip(), close_time.strip().replace("00:00", "23:59"))
        return oh

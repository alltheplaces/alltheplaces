from typing import Any, Iterable

from chompjs import chompjs
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.react_server_components import parse_rsc


class CoffeeBerryGRSpider(Spider):
    name = "coffee_berry_gr"
    item_attributes = {"brand": "Coffee Berry", "brand_wikidata": "Q115323784"}
    start_urls = ["https://coffeeberry.coffee/en/stores"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        scripts = response.xpath("//script[starts-with(text(), 'self.__next_f.push')]/text()").getall()
        objs = [chompjs.parse_js_object(s) for s in scripts]
        rsc = "".join([s for n, s in objs]).encode()
        data = dict(parse_rsc(rsc))
        days = [DAYS[-1]] + DAYS[:-1]  # Source dayOfWeek runs 0=Sunday to 6=Saturday

        for store in DictParser.get_nested_key(data, "initialStores"):
            item = DictParser.parse(store)
            item["branch"] = item.pop("name")

            opening_hours = OpeningHours()
            for day in store["takeawaySchedule"] or []:
                if not day["active"]:
                    opening_hours.set_closed(days[day["dayOfWeek"]])
                    continue
                for time_range in day["timeRanges"]:
                    opening_hours.add_range(days[day["dayOfWeek"]], time_range["start"], time_range["end"])
            item["opening_hours"] = opening_hours

            apply_category(Categories.CAFE, item)
            yield item

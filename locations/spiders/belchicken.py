import json
from typing import Any, AsyncIterator

from scrapy import Request, Selector, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day

REGIONS = {
    "Flanders": "BE",
    "Brussels": "BE",
    "Wallonie": "BE",
    "Germany": "DE",
    "France": "FR",
    "Netherlands": "NL",
    "Italy": "IT",
    "Burkina Faso": "BF",
}


class BelchickenSpider(Spider):
    name = "belchicken"
    item_attributes = {"brand": "Belchicken", "brand_wikidata": "Q139504961"}

    async def start(self) -> AsyncIterator[Any]:
        yield Request(url="https://belchicken.com/restaurants/")

    def parse(self, response: Response, **kwargs: Any) -> Any:
        script = response.xpath('//script[@id="bcl-locator-js-extra"]/text()').get()
        data, _ = json.JSONDecoder().raw_decode(script, script.index("{"))
        for location in data["restaurants"]:
            item = DictParser.parse(location)
            item["ref"] = str(location["id"])
            item["branch"] = item.pop("name").removeprefix("Belchicken").strip("- ")
            item["country"] = REGIONS[location["regions"][0]]
            if parts := [t.strip() for t in Selector(text=location["hours"]).xpath("//text()").getall() if t.strip()]:
                oh = OpeningHours()
                for day, hours in zip(parts[::2], parts[1::2]):
                    if hours == "Closed":
                        oh.set_closed(sanitise_day(day))
                    else:
                        oh.add_range(day, *hours.split("–"), time_format="%H:%M")
                item["opening_hours"] = oh
            apply_category(Categories.FAST_FOOD, item)
            yield item

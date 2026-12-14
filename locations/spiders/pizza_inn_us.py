from typing import Iterable

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.storefinders.where2getit import Where2GetItSpider


class PizzaInnUSSpider(Where2GetItSpider):
    name = "pizza_inn_us"
    item_attributes = {"brand": "Pizza Inn", "brand_wikidata": "Q4118850"}
    api_endpoint = "https://locations.pizzainn.com/rest/getlist"
    api_key = "AA5DDEB0-D8DD-441C-91FC-A3FB3AA82D54"

    def parse_item(self, item: Feature, location: dict, **kwargs) -> Iterable[Feature]:
        item.pop("name", None)

        oh = OpeningHours()
        for day in DAYS_FULL:
            open_time = location.get("{}_open".format(day.lower()))
            close_time = location.get("{}_close".format(day.lower()))
            if open_time and close_time:
                oh.add_range(day=day, open_time=open_time, close_time=close_time)
        item["opening_hours"] = oh

        apply_category(Categories.FAST_FOOD, item)

        yield item

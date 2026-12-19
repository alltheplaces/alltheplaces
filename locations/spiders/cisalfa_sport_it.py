from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FROM_SUNDAY, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

CISALFA = {"brand": "Cisalfa Sport", "brand_wikidata": "Q113535511"}
INTERSPORT = {"brand": "Intersport", "brand_wikidata": "Q666888"}


class CisalfaSportITSpider(JSONBlobSpider):
    """Cisalfa Group store network: Cisalfa Sport, Intersport Italia and the group's smaller chains"""

    name = "cisalfa_sport_it"
    locations_key = "stores"

    async def start(self) -> AsyncIterator[JsonRequest]:
        # The Intersport Italia store finder key returns the whole group, the Cisalfa one only Cisalfa stores
        yield JsonRequest(
            url="https://api.retailtune.com/storelocator/it/?rt_api_key=zLDDAzdJCeiU5Tm5SseBcnoJLqJgtDvnoFNePor7WLI4JGUfF8Nuk27PQsLFnTQz5Q9xdDQWvaS5ExelujEMGYfmNHwjvD9o7AC8",
            headers={"Origin": "https://stores.intersport.it", "Referer": "https://stores.intersport.it/"},
        )

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        store_type = feature["storeTypes"][0]["name"]
        if store_type == "Cisalfa Sport Outlet":
            item.update(CISALFA)
            item["branch"] = item.pop("name").removeprefix("Cisalfa Outlet ")
            item["name"] = "Cisalfa Outlet"
        elif store_type == "Cisalfa Sport":
            item.update(CISALFA)
            item["branch"] = item.pop("name").removeprefix("Cisalfa Sport ")
        elif store_type.startswith("Intersport"):
            item.update(INTERSPORT)
            item["branch"] = item.pop("name").removeprefix("Intersport ")
        else:
            item["brand"] = store_type

        item["state"] = feature["region"].get("name")
        item["country"] = feature["country"]["alpha2"]

        item["opening_hours"] = OpeningHours()
        for day, shifts in zip(DAYS_FROM_SUNDAY, feature["openingHours"]):
            # [] is closed, None is unknown
            if shifts == []:
                item["opening_hours"].set_closed(day)
            for open_time, close_time in shifts or []:
                item["opening_hours"].add_range(day, open_time, close_time)

        apply_category(Categories.SHOP_SPORTS, item)
        yield item

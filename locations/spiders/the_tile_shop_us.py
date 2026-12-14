import re
from typing import AsyncIterator, Iterable

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.geo import postal_regions
from locations.hours import DAYS, DAYS_FULL, OpeningHours
from locations.items import Feature


class TheTileShopUSSpider(Spider):
    name = "the_tile_shop_us"
    item_attributes = {"brand": "The Tile Shop", "brand_wikidata": "Q116506012"}

    async def start(self) -> AsyncIterator[Request]:
        # The locator API only returns the 4 nearest stores per ZIP code, so seed
        # one ZIP code per ZIP3 area and follow up with each store's own ZIP code.
        zip_codes = {}
        for region in postal_regions("US", consolidate_cities=True):
            zip_codes.setdefault(region["postal_region"][:3], region["postal_region"])
        for zip_code in zip_codes.values():
            yield Request(url=f"https://middleware-prod.tileshop.io/api/Stores/Nearest?zipCode={zip_code}")

    def parse(self, response: TextResponse) -> Iterable[Feature | Request]:
        for store in response.json()["Stores"]:
            yield Request(url=f"https://middleware-prod.tileshop.io/api/Stores/Nearest?zipCode={store['PostalCode']}")

            item = DictParser.parse(store)
            item["branch"] = store["StoreName"]
            item.pop("name")
            item["phone"] = store["Phone1"]

            opening_hours = OpeningHours()
            for day, full_day in zip(DAYS, DAYS_FULL):
                hours = store[f"{full_day}Hours"]
                if hours == "CLOSED":
                    opening_hours.set_closed(day)
                else:
                    open_time, close_time = hours.split(" - ")
                    opening_hours.add_range(day, open_time, close_time, time_format="%I:%M%p")
            item["opening_hours"] = opening_hours

            if place_id := re.search(r"placeid=([\w-]+)", store["ReviewUrl"]):
                item["extras"]["ref:google:place_id"] = place_id.group(1)

            apply_category(Categories.SHOP_TILES, item)
            yield item

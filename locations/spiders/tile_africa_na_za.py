from json import loads
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature


class TileAfricaNAZASpider(Spider):
    name = "tile_africa_na_za"
    item_attributes = {"brand": "Tile Africa", "brand_wikidata": "Q130413927"}
    start_urls = ["https://www.tileafrica.co.za/storelocator"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        hours = {}
        for card in response.xpath("//article[.//a[contains(@href, '/reviews/id/')]]"):
            ref = card.xpath(".//a[contains(@href, '/reviews/id/')]/@href").re_first(r"/id/(\d+)")
            hours[ref] = OpeningHours()
            for day in card.xpath(".//dl/dt"):
                times = [t.strip() for t in day.xpath("following-sibling::dd[1]").xpath("string()").get().split("–")]
                if len(times) == 2:
                    hours[ref].add_range(day.xpath("normalize-space()").get(), *times, time_format="%H:%M:%S")
                else:
                    hours[ref].set_closed(day.xpath("normalize-space()").get())

        config = loads(
            response.xpath('//script[contains(text(), "alpineStoreLocatorConfig")]/text()').re_first(
                r"alpineStoreLocatorConfig = ({.+?});\n"
            )
        )
        for location in config["stores"]:
            item = DictParser.parse(location)
            item["ref"] = str(location["entity_id"])
            item["branch"] = item.pop("name").removeprefix("Tile Africa ")
            item["country"] = location["country_id"]
            item["state"] = location["region"]
            item.pop("email", None)
            item["opening_hours"] = hours.get(item["ref"])
            apply_category(Categories.SHOP_TILES, item)
            yield item

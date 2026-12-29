import json
import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.items import Feature


class BlackjackPizzaUSSpider(Spider):
    name = "blackjack_pizza_us"
    item_attributes = {"brand": "Blackjack Pizza", "brand_wikidata": "Q4923061"}
    start_urls = ["https://blackjackpizza.com/blackjack-locations/"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        locations = json.loads(re.search(r"var gtutilizeLocations = (\[.*?\]);", response.text, re.DOTALL).group(1))
        for location in locations:
            item = DictParser.parse(
                {
                    "id": location["id"],
                    "name": location["locationTitle"],
                    "phone": location["locationPhone"],
                    "lat": location["lat"],
                    "lon": location["lon"],
                    "address": location["full_address"],
                    "city": location["city_address"],
                    "state": location["state_abbr"],
                    "website": location["locationLink"],
                }
            )
            item["branch"] = item.pop("name")
            apply_category(Categories.FAST_FOOD, item)
            yield item

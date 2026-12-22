import json
import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature


class FourSquareNZSpider(Spider):
    name = "four_square_nz"
    item_attributes = {"brand": "Four Square", "brand_wikidata": "Q5475558"}
    start_urls = ["https://www.foursquare.co.nz/store-finder"]

    def parse(self, response: TextResponse, **kwargs: Any) -> Iterable[Feature]:
        stream = "".join(
            json.loads(chunk)
            for chunk in re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', response.text)
        )
        stores, _ = json.JSONDecoder().raw_decode(stream[stream.index("[", stream.index('"allStoresProps":')) :])
        for store in stores:
            contact = store["contactDetails"]
            item = DictParser.parse(
                {
                    "name": store["title"],
                    "ref": store["sitecoreId"],
                    "address": contact["address"],
                    "phone": contact["phone"],
                    "latitude": contact["latitude"],
                    "longitude": contact["longitude"],
                    "website": response.urljoin(store["url"]),
                }
            )
            item["branch"] = item.pop("name").removeprefix("Four Square ")
            if match := re.search(r"(\d{4})\s*$", contact["address"]):
                item["postcode"] = match.group(1)

            item["opening_hours"] = OpeningHours()
            for day, times in store["openingHours"].items():
                if times["closed"] or times["openFrom"] == "Closed":
                    item["opening_hours"].set_closed(day)
                else:
                    item["opening_hours"].add_range(
                        day,
                        times["openFrom"].strip(),
                        times["openUntil"].strip(),
                        time_format=["%I:%M%p", "%I.%M%p"],
                    )

            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item

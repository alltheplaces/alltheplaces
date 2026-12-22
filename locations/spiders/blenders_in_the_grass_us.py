import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature

NEXT_FLIGHT_REGEX = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')


class BlendersInTheGrassUSSpider(Spider):
    name = "blenders_in_the_grass_us"
    item_attributes = {"brand": "Blenders in the Grass"}
    start_urls = ["https://www.drinkblenders.com/stores"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for chunk in NEXT_FLIGHT_REGEX.findall(response.text):
            text = json.loads(chunk)
            if (start := text.find('{"stores":[')) == -1:
                continue
            stores, _ = json.JSONDecoder().raw_decode(text[start:])
            break
        else:
            return

        for location in stores["stores"]:
            item = Feature(
                ref=location["merchantId"],
                branch=location["name"],
                street_address=location["street"].title(),
                city=location["city"].title(),
                state=location["state"],
                postcode=location["zipCode"],
                country="US",
                lat=location["latitude"],
                lon=location["longitude"],
                phone=location["phoneNumber"],
            )

            item["opening_hours"] = OpeningHours()
            try:
                for rule in location["weeklyHours"]:
                    if rule["opens"] < 0:
                        item["opening_hours"].set_closed(rule["day"])
                        continue
                    item["opening_hours"].add_range(
                        rule["day"], "{:04}".format(rule["opens"]), "{:04}".format(rule["closes"]), time_format="%H%M"
                    )
            except Exception as e:
                self.logger.warning("Failed to parse opening hours for {}: {}".format(location["name"], e))
                item["opening_hours"] = None

            apply_category(Categories.FAST_FOOD, item)
            item["extras"]["cuisine"] = "juice"
            yield item

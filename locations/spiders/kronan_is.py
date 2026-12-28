import json
import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class KronanISSpider(Spider):
    name = "kronan_is"
    item_attributes = {"brand": "Krónan", "brand_wikidata": "Q16419327"}
    start_urls = ["https://kronan.is/verslanir"]
    drop_attributes = {"phone", "email"}

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        chunks = re.findall(r'self\.__next_f\.push\(\[1,(".*?")\]\)', response.text, re.S)
        payload = "".join(json.loads(chunk) for chunk in chunks)
        start = payload.index('"storesInfo":') + len('"storesInfo":')
        stores, _ = json.JSONDecoder().raw_decode(payload[start:])

        for store in stores:
            if store["city"].isdigit() and not store["postalCode"].isdigit():
                store["city"], store["postalCode"] = store["postalCode"], store["city"]
            store["street_address"] = store.pop("address")
            item = DictParser.parse(store)
            item["ref"] = str(store["id"])
            item["branch"] = item.pop("name").removeprefix("Krónan ")
            item["website"] = f"https://kronan.is/verslanir/{store['id']}"

            lat, lon = map(float, re.search(r"POINT \(([^ ]+) ([^)]+)\)", store["geoLocation"]).groups())
            if lat < 0:
                lat, lon = lon, lat
            item["lat"] = lat
            item["lon"] = lon

            oh = OpeningHours()
            hours = store["openingHours"]
            if "alla daga" in hours:
                open_time, close_time = re.search(r"(\d+)-(\d+)", hours).groups()
                oh.add_days_range(DAYS, f"{open_time}:00", f"{close_time}:00")
            else:
                for days, times in re.findall(r"(.+?): (\d+-\d+)", hours):
                    open_time, close_time = times.split("-")
                    day_range = DAYS[:5] if days.startswith("Mánudaga") else DAYS[5:]
                    oh.add_days_range(day_range, f"{open_time}:00", f"{close_time}:00")
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item

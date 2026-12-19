import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS, DAYS_DE, OpeningHours


class DeinfachDESpider(Spider):
    name = "deinfach_de"
    item_attributes = {"brand": "DeinFach", "brand_wikidata": "Q134622119"}
    # The location finder widget ships every locker as GeoJSON inside its bundle.
    start_urls = ["https://standortfinder.deinfach.de/location-finder-widget.es.js"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        lockers = re.search(r"JSON\.parse\('(\[\{\"type\":\"Feature\".*?)'\)", response.text).group(1)
        for location in json.loads(lockers.replace("\\'", "'")):
            properties = location["properties"]
            if properties["operatingStatus"] == "außer Betrieb":
                continue
            item = DictParser.parse(properties["address"])
            item["ref"] = properties["podId"]
            item["lat"], item["lon"] = location["geometry"]["coordinates"]

            times = properties["openingTimes"]
            item["opening_hours"] = oh = OpeningHours()
            if isinstance(times, list):
                for rule in times:
                    oh.add_range(DAYS_DE[rule["day"]], rule["open"], rule["close"])
            elif m := re.fullmatch(r"(all|mon-sat)-(\d+)-(\d+)", times):
                oh.add_days_range(
                    DAYS if m.group(1) == "all" else DAYS[:6],
                    f"{m.group(2)}:00",
                    f"{m.group(3)}:00".replace("24:00", "23:59"),
                )

            partners = properties["logisticPartners"]
            apply_yes_no(Extras.PARCEL_MAIL_IN, item, any(p["isDropOffPossible"] for p in partners))
            apply_yes_no(Extras.PARCEL_PICKUP, item, any(p["isPickupPossible"] for p in partners))
            apply_category(Categories.PARCEL_LOCKER, item)
            yield item

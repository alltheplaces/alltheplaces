import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature


class ComptoirDeLOursFRSpider(Spider):
    name = "comptoir_de_l_ours_fr"
    item_attributes = {"brand": "Comptoir de l'Ours", "brand_wikidata": "Q142533829"}
    start_urls = ["https://sl-front.proguscommerce.com/api/locations?shopId=4626"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        for location in response.json():
            item = DictParser.parse(location)
            item["branch"] = (
                item.pop("name").removeprefix("Comptoir de l'Ours").removeprefix("Comptoir de l'ours").strip("- ")
            )
            item["street_address"] = item.pop("addr_full")
            if item.get("image") and not item["image"].startswith("http"):
                item["image"] = None
            if item.get("website") and not item["website"].startswith("http"):
                item["website"] = None

            item["opening_hours"] = OpeningHours()
            for rule in location["openingHours"].splitlines():
                if not rule.split() or not (day := sanitise_day(rule.split()[0], DAYS_FR)):
                    continue
                if "fermé" in rule.lower():
                    item["opening_hours"].set_closed(day)
                    continue
                times = re.findall(r"(\d{1,2})h(\d{2})?", rule)
                for (open_hour, open_min), (close_hour, close_min) in zip(times[::2], times[1::2]):
                    item["opening_hours"].add_range(
                        day, f"{open_hour}:{open_min or '00'}", f"{close_hour}:{close_min or '00'}"
                    )

            apply_category(Categories.SHOP_PAINT, item)
            yield item

import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import CLOSED_FR, DAYS_FR, OpeningHours
from locations.items import Feature


class ComptoirDeLOursFRSpider(Spider):
    name = "comptoir_de_l_ours_fr"
    item_attributes = {"brand": "Comptoir de l'Ours", "brand_wikidata": "Q142533829"}
    start_urls = ["https://sl-front.proguscommerce.com/api/locations?shopId=4626"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for location in response.json():
            item = DictParser.parse(location)
            item["postcode"] = location["zipCode"]
            item["street_address"] = item.pop("addr_full")
            if item.get("website") and not item["website"].startswith("http"):
                item["website"] = "https://" + item["website"]
            # National brand page repeated on most locations, not branch-specific
            if item.get("facebook") == "https://www.facebook.com/ComptoirdeloursNational":
                item.pop("facebook")
            name = item.pop("name")
            if match := re.match(r"(?i)Comptoir de l'Ours\s*-?\s*(.+)", name):
                item["branch"] = match.group(1)
            else:
                item["branch"] = name
            if hours := location["openingHours"].strip():
                hours = re.sub(r"(?i)Vendredi matin", "Vendredi", hours)
                hours = re.sub(r"(\d{1,2})h(\d{2})", r"\1:\2", hours)
                hours = re.sub(r"(\d{1,2})h(?!\d)", r"\1:00", hours)
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string(hours, days=DAYS_FR, closed=CLOSED_FR)
            apply_category(Categories.SHOP_PAINT, item)
            yield item

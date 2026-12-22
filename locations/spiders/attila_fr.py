import html
import json
import re

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_FR, DAYS_FR, DELIMITERS_FR, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class AttilaFRSpider(Spider):
    name = "attila_fr"
    item_attributes = {"brand": "Attila"}
    start_urls = ["https://www.attila.fr/nos-agences/"]

    def parse(self, response: Response):
        agencies = json.loads(html.unescape(response.xpath("//div[@id='att-agencies-map']/@data-agencies").get()))
        shared_phones = {
            p for p in (a["phone"] for a in agencies) if p and sum(1 for a in agencies if a["phone"] == p) > 1
        }
        for agency in agencies:
            item = Feature()
            item["ref"] = str(agency["id"])
            item["branch"] = agency["title"].removeprefix("ATTILA").strip()
            item["lat"] = agency["lat"]
            item["lon"] = agency["lng"]
            item["website"] = agency["url"]
            if agency["phone"] not in shared_phones:
                item["phone"] = agency["phone"]
            address_lines = [line.strip() for line in agency["address"].split("</br>") if line.strip()]
            if len(address_lines) > 2:
                item["street_address"] = merge_address_lines(address_lines[1:-1])
                item["postcode"], item["city"] = re.search(r"(\d{5})\s+(.+)$", address_lines[-1]).groups()
            else:
                item["addr_full"] = address_lines[0]
            oh = OpeningHours()
            hours = re.sub(r"<[^>]+>", " ", agency["hours"])
            hours = html.unescape(hours)
            hours = re.sub(r"(\d)\s*h\s*(\d\d)?", lambda m: f"{m.group(1)}:{m.group(2) or '00'}", hours)
            hours = re.sub(r"\bet\b", ",", hours)
            oh.add_ranges_from_string(
                re.sub(r"\s+", " ", hours).strip(), days=DAYS_FR, delimiters=DELIMITERS_FR, closed=CLOSED_FR
            )
            item["opening_hours"] = oh
            apply_category(Categories.CRAFT_ROOFER, item)
            yield item

import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature, set_closed, set_temporarily_closed


class GuacMexiGrillCASpider(Spider):
    name = "guac_mexi_grill_ca"
    item_attributes = {"brand": "Guac Mexi Grill", "brand_wikidata": "Q123865514"}
    start_urls = ["https://guacmexigrill.ca/locations"]

    def parse(self, response: Response, **kwargs) -> Iterable[Feature]:
        for card in response.css("div.loc-card"):
            item = Feature()
            item["ref"] = card.css(".loc-num::text").get()
            item["branch"] = card.css(".loc-city::text").get()
            item["city"] = item["branch"].split(" — ")[0]
            item["state"] = card.attrib["data-prov"]
            item["country"] = "CA"
            item["lat"] = card.attrib["data-lat"]
            item["lon"] = card.attrib["data-lng"]
            address = " ".join(card.css(".loc-addr ::text").getall()).strip()
            item["addr_full"] = address
            if match := re.search(r"[A-Z]\d[A-Z] ?\d[A-Z]\d", address):
                item["postcode"] = match.group()
            item["phone"] = card.css(".loc-phone::text").get()

            if status := card.css(".loc-status--closed::text").get():
                if "Permanently" in status:
                    set_closed(item)
                else:
                    set_temporarily_closed(item)
            else:
                hours_text = " ".join(card.css(".loc-hours ::text").getall()).strip()
                if "(" not in hours_text:  # one card publishes seasonal hours only
                    oh = OpeningHours()
                    try:
                        for segment in hours_text.split(" · "):
                            days, times = segment.split(": ")
                            for day in days.split(", "):
                                oh.add_ranges_from_string(f"{day}: {times}")
                        item["opening_hours"] = oh
                    except Exception:
                        pass

            apply_category(Categories.FAST_FOOD, item)
            yield item

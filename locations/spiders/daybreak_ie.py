import re
from typing import Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category, apply_yes_no
from locations.items import Feature


class DaybreakIESpider(Spider):
    name = "daybreak_ie"
    item_attributes = {"brand": "Daybreak", "brand_wikidata": "Q112901144"}
    start_urls = ["https://daybreakireland.ie/locations/"]

    def parse(self, response: Response, **kwargs) -> Iterable[Request]:
        for county in response.css("#countySelect option::attr(value)").getall():
            if county:
                yield Request(
                    url=f"https://daybreakireland.ie/wp-json/app/get_stores?county={county}",
                    callback=self.parse_stores,
                )

    def parse_stores(self, response: Response, **kwargs) -> Iterable[Feature]:
        for store in response.json():
            if not store["lat"] or not store["lng"]:
                continue
            lat = float(store["lat"].split(",")[0])
            lon = float(store["lng"])
            if not (51.4 < lat < 55.4 and -10.7 < lon < -5.9):
                continue

            item = Feature()
            item["ref"] = str(store["id"])
            item["lat"] = lat
            item["lon"] = lon
            item["branch"] = re.sub(r"\s+", " ", store["title"].replace("Daybreak", "")).strip()
            if store["landline"]:
                item["phone"] = store["landline"]

            address = store["address"].removesuffix(", -")
            if match := re.search(r",\s*([A-Z]\d{2}\s?[A-Z0-9]{4})$", address):
                item["postcode"] = match.group(1)
                address = address[: match.start()]
            item["addr_full"] = address

            apply_category(Categories.SHOP_CONVENIENCE, item)
            apply_yes_no("sells:alcohol", item, store["offlicence"] == "Off Licence")

            yield item

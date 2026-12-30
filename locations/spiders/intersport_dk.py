import json
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DK, OpeningHours
from locations.items import Feature


class IntersportDKSpider(Spider):
    name = "intersport_dk"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    start_urls = ["https://intersport.dk/pages/butikker"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for location in json.loads(response.xpath('//script[@id="map-data"]/text()').get())["locations"]:
            address = location["address"]
            item = Feature()
            item["ref"] = location["storeId"]
            item["branch"] = location["name"].removeprefix("INTERSPORT ")
            item["street_address"] = address["address1"]
            item["postcode"] = address["postal_code"]
            item["city"] = address["city"]
            item["phone"] = address["phone"]
            item["email"] = location["email"]
            # Most coordinates use a decimal comma
            if address["latitude"] and address["longitude"]:
                item["lat"] = address["latitude"].replace(",", ".")
                item["lon"] = address["longitude"].replace(",", ".")

            # Regular hours come first; special (e.g. Christmas) hours follow after a blank line
            hours = (
                location["openingHours"].split("\n\n")[0].replace("Alle dage", "Mandag - Søndag").replace(" og ", " - ")
            )
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours, days=DAYS_DK, closed=["lukket"])

            apply_category(Categories.SHOP_SPORTS, item)
            yield item

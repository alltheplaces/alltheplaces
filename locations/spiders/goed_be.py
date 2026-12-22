import json
import re
from typing import Any, AsyncIterator

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import OpeningHours
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser


class GoedBESpider(Spider):
    name = "goed_be"
    item_attributes = {"brand": "Goed", "brand_wikidata": "Q130234412"}

    async def start(self) -> AsyncIterator[Request]:
        yield Request("https://www.goed.be/nl/vestigingen")

    def parse(self, response: Response, **kwargs: Any) -> Any:
        stores = re.search(r'\\"json\\":\s*(\[.+?\])},\\"dataUpdateCount\\"', response.text).group(1)
        for location in json.loads(json.loads(f'"{stores}"')):
            item = Feature()
            item["ref"] = location["slug"]
            item["branch"] = location["name"]
            item["lat"] = location["coordinates"]["latitude"]
            item["lon"] = location["coordinates"]["longitude"]
            item["street_address"] = " ".join(filter(None, [location["street"], location["box"]]))
            item["city"] = location["city"]
            item["country"] = location["country"]
            item["email"] = location["email"]
            item["website"] = f"https://www.goed.be/nl/vestigingen/{location['slug']}"
            apply_category(Categories.SHOP_MEDICAL_SUPPLY, item)
            apply_yes_no(Extras.PARKING, item, location["parkingAtDoor"])

            item["opening_hours"] = OpeningHours()
            for day in location["openingHours"]:
                if not day["timeSlots"]:
                    item["opening_hours"].set_closed(day["short"])
                for slot in day["timeSlots"]:
                    item["opening_hours"].add_range(day["short"], *slot.split("-"))

            yield Request(item["website"], self.parse_details, cb_kwargs={"item": item})

    def parse_details(self, response: Response, item: Feature) -> Any:
        ld = LinkedDataParser.find_linked_data(response, "LocalBusiness")
        item["postcode"] = ld["address"]["postalCode"]
        item["image"] = ld.get("image")
        yield item

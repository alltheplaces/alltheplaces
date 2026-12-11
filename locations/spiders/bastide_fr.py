from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class BastideFRSpider(Spider):
    name = "bastide_fr"
    item_attributes = {
        "brand": "Bastide le confort médical",
        "brand_wikidata": "Q2887693",
        "name": "Bastide",
    }
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://www.bastideleconfortmedical.com/ajax.V1.php/fr_FR/Rbs/Storelocator/Store/",
            headers={"X-HTTP-Method-Override": "GET"},
            data={
                "websiteId": 100190,
                "sectionId": 100190,
                "pageId": 100542,
                "data": {
                    "currentStoreId": 0,
                    "distanceUnit": "kilometers",
                    "distance": "20000kilometers",
                    "coordinates": {"latitude": 0, "longitude": 0},
                    "commercialSign": 0,
                },
                "dataSets": "coordinates,address,card,allow,hours",
                "URLFormats": "canonical",
                "visualFormats": "original",
                "pagination": "0,5000",
            },
        )

    def parse(self, response, **kwargs):
        for store in response.json()["items"]:
            address = store["address"]["fields"]
            item = Feature()
            item["ref"] = store["common"]["code"]
            item["branch"] = store["common"]["title"].removeprefix("Bastide Le Confort Médical ")
            item["website"] = store["common"]["URL"]["canonical"]
            item["lat"] = store["coordinates"]["latitude"]
            item["lon"] = store["coordinates"]["longitude"]
            item["street_address"] = address.get("street")
            item["postcode"] = address.get("zipCode")
            item["city"] = address.get("locality")
            item["country"] = address.get("countryCode")
            item["phone"] = store["card"].get("phone")
            item["email"] = store["card"].get("email")
            if visuals := store["common"].get("visuals"):
                item["image"] = visuals[0]["original"]

            oh = OpeningHours()
            for rule in store["hours"]["openingHours"]:
                day = DAYS[(rule["num"] - 1) % 7]
                sessions = [(rule.get("amBegin"), rule.get("amEnd")), (rule.get("pmBegin"), rule.get("pmEnd"))]
                if not any(any(session) for session in sessions):
                    oh.set_closed(day)
                for open_time, close_time in sessions:
                    if open_time and close_time:
                        oh.add_range(day, open_time, close_time)
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_MEDICAL_SUPPLY, item)
            yield item

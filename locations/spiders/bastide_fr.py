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
            if item["email"] and item["email"].lower() in (
                "contact+location@bastide-medical.fr",
                "logistique-achats@bastide-dordogne.fr",
            ):
                item["email"] = None
            if visuals := store["common"].get("visuals"):
                item["image"] = visuals[0]["original"]

            oh = OpeningHours()
            for rule in store["hours"]["openingHours"]:
                day = DAYS[(rule["num"] - 1) % 7]
                am = (rule.get("amBegin"), rule.get("amEnd"))
                pm = (rule.get("pmBegin"), rule.get("pmEnd"))
                if all(t in (None, "", "00:00") for t in (*am, *pm)):
                    oh.set_closed(day)
                elif am[0] and not am[1] and not pm[0] and pm[1]:
                    # continuous day stored as amBegin..pmEnd with empty amEnd/pmBegin
                    oh.add_range(day, am[0], pm[1])
                else:
                    for begin, end in (am, pm):
                        if begin and end:
                            oh.add_range(day, begin, end)
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_MEDICAL_SUPPLY, item)
            yield item

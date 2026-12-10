from typing import Any, AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines

QUERY = """
query {
  storesByAddress(address: "France", page: 0, size: 700) {
    facilities {
      facility {
        facilityType
        facilityId
        name
        address { addressLine1 addressLine2 postalCode city country }
        location { latitude longitude }
        contactInfo { phoneNumber }
        openingHours { dayOfWeek isOpen periods { openTime closeTime } }
      }
    }
  }
}
"""


class SoneparFRSpider(Spider):
    name = "sonepar_fr"
    item_attributes = {"brand": "Sonepar", "brand_wikidata": "Q2301315"}
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://www.sonepar.fr/graphql",
            data={"query": QUERY},
            headers={"x-opco-id": "FRA-CONNECT", "x-opco": "fra-connect", "Accept-Language": "fr-FR"},
        )

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for entry in response.json()["data"]["storesByAddress"]["facilities"]:
            store = entry["facility"]
            if store["facilityType"] != "BRANCH":
                continue
            item = Feature()
            item["ref"] = store["facilityId"]
            item["branch"] = store["name"]
            item["lat"] = store["location"]["latitude"]
            item["lon"] = store["location"]["longitude"]
            item["street_address"] = merge_address_lines(
                [store["address"]["addressLine1"], store["address"]["addressLine2"]]
            )
            item["city"] = store["address"]["city"]
            item["postcode"] = store["address"]["postalCode"]
            item["country"] = {"FRA": "FR", "MCO": "MC"}[store["address"]["country"]]
            item["phone"] = store["contactInfo"]["phoneNumber"]

            oh = OpeningHours()
            for day in store["openingHours"]:
                day_name = sanitise_day(day["dayOfWeek"])
                if not day["isOpen"]:
                    oh.set_closed(day_name)
                    continue
                for period in day["periods"]:
                    oh.add_range(day_name, period["openTime"], period["closeTime"])
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_ELECTRICAL, item)
            yield item

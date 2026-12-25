from typing import Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.items import Feature


class GrandSeikoSpider(Spider):
    name = "grand_seiko"
    item_attributes = {"brand": "Grand Seiko", "brand_wikidata": "Q11300325"}
    api_key = "FFE10065-3A64-4B25-9315-1904CA428C33"
    start_urls = [f"https://www.grand-seiko.com/api/v2/countries?is_public_store=true&key={api_key}&language=en"]

    def parse(self, response: TextResponse) -> Iterable[JsonRequest]:
        # API uses non-ISO code "MF" for United Arab Emirates.
        countries = {
            c["id"]: "AE" if c["code"] == "MF" else c["code"] for c in response.json()["countries"] if c["code"]
        }
        yield JsonRequest(
            f"https://www.grand-seiko.com/api/v2/stores?is_public_store=true&key={self.api_key}&language=en&country={','.join(countries)}&unit=99999",
            callback=self.parse_stores,
            cb_kwargs={"countries": countries},
        )

    def parse_stores(self, response: TextResponse, countries: dict[str, str]) -> Iterable[Feature]:
        for location in response.json()["stores"]:
            if not any(t["store_type_name"] == "Grand Seiko Boutique" for t in location["store_type"]):
                continue
            if location["id"] == "785dc45e7ecc42afb22302087dcfee9b":  # Second listing of the Beverly Hills boutique
                continue
            item = DictParser.parse(location)
            item["street_address"] = item.pop("addr_full", None)
            item["city"] = location["city"][0]["name"] if location["city"] else None
            item["state"] = location["state"]["state_name"] if location["state"] else None
            item["country"] = countries[location["country_id"]]
            item["email"] = location["mail"]
            item["website"] = location["store_url"]
            apply_category(Categories.SHOP_WATCHES, item)
            yield item

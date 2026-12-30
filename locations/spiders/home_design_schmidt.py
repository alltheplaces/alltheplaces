import re
from typing import AsyncIterator, Iterable

import chompjs
from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser
from locations.pipelines.address_clean_up import merge_address_lines

# French overseas numbers are sometimes listed with +33 on the locator;
# map their national prefixes to the proper country calling code.
OVERSEAS_COUNTRY_CODES = {
    "590": "+590",  # Guadeloupe, Saint-Martin, Saint-Barthelemy
    "596": "+596",  # Martinique
    "594": "+594",  # French Guiana
    "262": "+262",  # Reunion
    "269": "+262",  # Mayotte
    "508": "+508",  # Saint-Pierre-et-Miquelon
    "690": "+590",
    "691": "+590",
    "696": "+596",
    "697": "+596",
    "694": "+594",
    "692": "+262",
    "693": "+262",
    "639": "+262",
}


class HomeDesignSchmidtSpider(Spider):
    name = "home_design_schmidt"
    item_attributes = {"brand": "Schmidt", "brand_wikidata": "Q3487620"}
    locator_urls = [
        "https://www.home-design.schmidt/fr-fr/magasins",
        "https://www.home-design.schmidt/fr-be/magasins",
        "https://www.home-design.schmidt/fr-ch/magasins",
        "https://www.home-design.schmidt/es-es/tiendas",
        "https://www.home-design.schmidt/nl-nl/showrooms",
        "https://www.home-design.schmidt/nl-be/showrooms",
        "https://www.home-design.schmidt/de-de/kuechenstudios",
    ]

    async def start(self) -> AsyncIterator[Request]:
        for url in self.locator_urls:
            yield Request(url)

    def parse(self, response: TextResponse) -> Iterable[Request]:
        data_raw = response.xpath('//script[contains(text(), "STORES_MAP")]/text()').get()
        stores = chompjs.parse_js_object(data_raw.split("=", 1)[1])["Stores"]
        for store in stores:
            yield Request(
                response.urljoin(store["Url"]),
                callback=self.parse_store,
                cb_kwargs={"store": store, "locator_url": response.url},
            )

    def parse_store(self, response: TextResponse, store: dict, locator_url: str) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = store["StoreId"]
        item["branch"] = store["StoreName"]
        item["lat"] = store["Latitude"]
        item["lon"] = store["Longitude"]
        item["street_address"] = merge_address_lines(
            [store.get("StreetLine1"), store.get("StreetLine2"), store.get("StreetLine3")]
        )
        item["city"] = store["City"]
        item["postcode"] = store["PostalCode"]
        item["country"] = locator_url.split("/")[3].split("-")[1].upper()
        item["phone"] = self.normalize_phone(store.get("PhoneNumber"), item["country"])
        item["email"] = store.get("StoreMail")
        item["website"] = response.url
        for ld_data in LinkedDataParser.iter_linked_data(response):
            opening_hours = LinkedDataParser.parse_opening_hours(ld_data)
            if opening_hours.day_hours:
                item["opening_hours"] = opening_hours
                break
        apply_category(Categories.SHOP_KITCHEN, item)
        yield item

    @staticmethod
    def normalize_phone(phone: str | None, country: str) -> str | None:
        if not phone:
            return None
        phone = phone.strip()
        digits = re.sub(r"\D", "", phone)
        if phone.startswith("+33"):
            digits = digits[2:]
        elif phone.startswith("0033"):
            digits = digits[4:]
        elif country != "FR":
            return phone
        if len(digits) == 10 and digits.startswith("0"):
            digits = digits[1:]
        if len(digits) != 9:
            return phone
        country_code = OVERSEAS_COUNTRY_CODES.get(digits[:3])
        if not country_code:
            return phone
        return f"{country_code} {digits[:3]} {digits[3:5]} {digits[5:7]} {digits[7:9]}"

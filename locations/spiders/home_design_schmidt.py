from typing import AsyncIterator, Iterable

import chompjs
from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser
from locations.pipelines.address_clean_up import merge_address_lines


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
        item["phone"] = store.get("PhoneNumber")
        item["email"] = store.get("StoreMail")
        item["website"] = response.url
        item["country"] = locator_url.split("/")[3].split("-")[1].upper()
        for ld_data in LinkedDataParser.iter_linked_data(response):
            opening_hours = LinkedDataParser.parse_opening_hours(ld_data)
            if opening_hours.day_hours:
                item["opening_hours"] = opening_hours
                break
        apply_category(Categories.SHOP_KITCHEN, item)
        yield item

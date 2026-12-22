import json
import re
from typing import Any, AsyncIterator, Iterable
from urllib.parse import urlencode

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_BR, DELIMITERS_PT, OpeningHours
from locations.items import Feature


class HeringBRSpider(Spider):
    name = "hering_br"
    item_attributes = {"brand": "Hering", "brand_wikidata": "Q5119055"}

    async def start(self) -> AsyncIterator[Request]:
        yield Request(
            "https://www.hering.com.br/api/graphql?operationName=StoreLocatorChoosesStates&operationHash=577885de8ab83a5c41a0701a6c29a6e5e0f81903&variables={}",
            callback=self.parse_states,
        )

    def parse_states(self, response: TextResponse, **kwargs: Any) -> Iterable[Request]:
        for state in response.json()["data"]["getStoreLocatorChoosesStates"]["states"]:
            variables = json.dumps({"states": [state["acronym"]]})
            yield Request(
                f"https://www.hering.com.br/api/graphql?operationName=StoreLocatorChoosesCities&operationHash=dbb87ef1ae08c22577299a72d6b45bf289556a73&variables={variables}",
                callback=self.parse_cities,
                cb_kwargs={"state": state["acronym"]},
            )

    def parse_cities(self, response: TextResponse, state: str, **kwargs: Any) -> Iterable[Request]:
        cities = [city["acronym"] for city in response.json()["data"]["getStoreLocatorChoosesCities"]["cities"]]
        # A long city list in one request is refused with a 403.
        for i in range(0, len(cities), 10):
            variables = {"states": [state], "cities": cities[i : i + 10], "neighborhood": None, "userToken": ""}
            params = {
                "operationName": "StoreLocatorChoosesStores",
                "operationHash": "1f303c2a8b76c6e2a48eb2017fe6da30b1f1829f",
                "variables": json.dumps(variables),
            }
            yield Request(f"https://www.hering.com.br/api/graphql?{urlencode(params)}")

    def parse(self, response: TextResponse, **kwargs: Any) -> Iterable[Feature]:
        for store in response.json()["data"]["getStoreLocatorChoosesStores"]["stores"]:
            # Cities without a store come back as an empty placeholder.
            if not store["sellerId"]:
                continue
            item = Feature()
            item["ref"] = store["sellerId"]
            item["lat"] = store["latitude"]
            item["lon"] = store["longitude"]
            item["street_address"] = store["rua"]
            item["city"] = store["cidade"]
            item["state"] = store["estado"]
            item["postcode"] = store["cep"]
            if store["telefone"]:
                item["phone"] = store["telefone"].replace(",null", "").replace(",", "; ")

            name = store["nomeLoja"]
            if name.startswith("Hering Kids "):
                item["branch"] = name.removeprefix("Hering Kids ").removeprefix("Shopping ")
                item["name"] = "Hering Kids"
            elif name.startswith("Hering Mega Store "):
                item["branch"] = name.removeprefix("Hering Mega Store ").removeprefix("Shopping ")
                item["name"] = "Hering Mega Store"
            elif name.startswith("Hering Outlet "):
                item["branch"] = name.removeprefix("Hering Outlet ")
                item["name"] = "Hering Outlet"
            elif name.startswith("Hering Store "):
                item["branch"] = name.removeprefix("Hering Store ").removeprefix("Shopping ")
                item["name"] = "Hering"

            if store["openingHours"]:
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string(
                    re.sub(
                        r"(\d{1,2})h(\d{2})?",
                        lambda m: f"{m[1]}:{m[2] or '00'}",
                        " ".join(store["openingHours"]).replace("Aberto 24h", "0h às 23h59"),
                    ),
                    days=DAYS_BR,
                    delimiters=DELIMITERS_PT,
                )

            apply_category(Categories.SHOP_CLOTHES, item)
            yield item

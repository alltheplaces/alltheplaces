from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature


class GiraffasBRSpider(Spider):
    name = "giraffas_br"
    item_attributes = {"brand": "Giraffas", "brand_wikidata": "Q5564100"}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://giraffas.alphacode.com.br/api/institucionallojas?listaEstados=1",
            headers={"X-Marca-Id": "1"},
            callback=self.parse_states,
        )

    def parse_states(self, response: TextResponse, **kwargs):
        for state in response.json()["data"]["estados"]:
            yield JsonRequest(
                url=f"https://giraffas.alphacode.com.br/api/institucionallojas?estado={state}&limite=500",
                headers={"X-Marca-Id": "1"},
            )

    def parse(self, response: TextResponse, **kwargs):
        for location in response.json()["data"]["lojas"]:
            item = Feature()
            item["ref"] = location["id"]
            item["branch"] = location["nome"]
            item["street_address"] = location["endereco"]
            item["city"] = location["cidade"]
            item["state"] = location["estado"]
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            apply_category(Categories.FAST_FOOD, item)
            yield item

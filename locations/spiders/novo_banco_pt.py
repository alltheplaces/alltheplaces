from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class NovoBancoPTSpider(Spider):
    name = "novo_banco_pt"
    item_attributes = {"brand": "Novo Banco", "brand_wikidata": "Q17488861"}
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[Any]:
        yield JsonRequest(
            url="https://srv.novobanco.pt/web/ocb/pesquisabalcoes/balcoesmap", headers={"x-nb-oc-channel": "5.2"}
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["data"]:
            if "codigo" not in location or location["codigo"] == "Codigo":
                continue
            if location["tipoEstrutura"] != "BL":
                continue

            item = Feature()
            item["ref"] = location["codigo"]
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            item["branch"] = location["designacao"]
            item["street_address"] = location["morada"]
            item["city"] = location["localidadePostal"]
            item["postcode"] = location["codigoPostal"]
            item["phone"] = location["telefone"]
            item["extras"]["fax"] = location["fax"]
            apply_category(Categories.BANK, item)
            yield item

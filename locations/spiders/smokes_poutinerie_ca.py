from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import FormRequest, Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class SmokesPoutinerieCASpider(Spider):
    name = "smokes_poutinerie_ca"
    item_attributes = {"brand": "Smoke's Poutinerie", "brand_wikidata": "Q7545801"}

    async def start(self) -> AsyncIterator[FormRequest]:
        yield FormRequest(
            url="https://smokespoutinerie.com/wp-admin/admin-ajax.php",
            formdata={"action": "get_all_stores"},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json().values():
            item = Feature()
            item["ref"] = location["ID"]
            item["branch"] = (
                location["na"]
                .removeprefix("Smoke's Poutinerie ")
                .removeprefix("Smoke’s Poutinerie ")
                .removeprefix("Smokes Poutinerie ")
            )
            item["website"] = location["gu"]
            item["street_address"] = location["st"]
            item["city"] = location["ct"]
            item["state"] = location["rg"]
            if postcode := location["zp"]:
                item["postcode"] = postcode
            if phone := location.get("te"):
                item["phone"] = phone
            item["lat"] = location["lat"]
            item["lon"] = location["lng"]
            apply_category(Categories.FAST_FOOD, item)
            yield item

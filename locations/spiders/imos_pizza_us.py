from typing import Any

from scrapy import FormRequest, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature, set_temporarily_closed


class ImosPizzaUSSpider(Spider):
    name = "imos_pizza_us"
    item_attributes = {"brand": "Imo's Pizza", "brand_wikidata": "Q6005623"}
    allowed_domains = ["www.imospizza.com"]

    async def start(self) -> Any:
        yield FormRequest(
            url="https://www.imospizza.com/wp/wp-admin/admin-ajax.php",
            formdata={"action": "get_all_stores", "lat": "", "lng": ""},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json().values():
            item = Feature()
            item["ref"] = location["ID"]
            item["branch"] = location["na"].removesuffix(" (Temporarily Closed)")
            item["lat"] = location["lat"]
            item["lon"] = location["lng"]
            item["street_address"] = location["st"].removeprefix("Imo's Pizza, ")
            item["city"] = location["ct"]
            item["state"] = location["rg"] if len(location["rg"]) == 2 else "MO"
            item["postcode"] = location["zp"]
            item["phone"] = location["te"]
            item["website"] = location["gu"]
            apply_category(Categories.FAST_FOOD, item)
            item["extras"]["cuisine"] = "pizza"
            if location["na"].endswith("(Temporarily Closed)"):
                set_temporarily_closed(item)
            yield item

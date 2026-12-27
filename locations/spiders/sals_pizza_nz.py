import json
from typing import Any

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class SalsPizzaNZSpider(Spider):
    name = "sals_pizza_nz"
    item_attributes = {"brand": "Sal's Pizza", "brand_wikidata": "Q115566078"}
    start_urls = ["https://www.sals.co.nz/pizzerias/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        stores, _ = json.JSONDecoder().raw_decode(response.text[response.text.find('[{"id":') :])
        for store in stores:
            yield Request(
                url=response.urljoin(f"/pizzerias/{store['slug']}/"),
                callback=self.parse_store,
                meta={"store": store},
            )

    def parse_store(self, response: Response, **kwargs: Any) -> Any:
        store = response.meta["store"]
        item = Feature()
        item["ref"] = str(store["id"])
        item["branch"] = store["title"]
        item["lat"] = store["lat"]
        item["lon"] = store["lng"]
        item["street_address"] = store["street_address"]
        item["website"] = response.url
        item["phone"] = response.css(".pizzeria-text h3::text").getall()[1]

        item["opening_hours"] = OpeningHours()
        for row in response.css(".pizzeria-text__store-hours table tr"):
            item["opening_hours"].add_ranges_from_string(" ".join(row.css("td::text").getall()))

        apply_category(Categories.FAST_FOOD, item)
        yield item

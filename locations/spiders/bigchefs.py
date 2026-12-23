from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class BigchefsSpider(AgileStoreLocatorSpider):
    name = "bigchefs"
    item_attributes = {"brand": "BigChefs", "brand_wikidata": "Q97832915"}
    allowed_domains = ["bigchefs.com.tr"]
    drop_attributes = {"email"}

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if "Academy" in item["name"]:
            return
        item["branch"] = (
            item.pop("name")
            .removeprefix("BIGCHEFS")
            .removeprefix("Big Chefs")
            .strip(" -")
            .removesuffix("Şubesi")
            .strip()
        )
        item["country"] = {
            "Türkiye": "TR",
            "Azerbaycan": "AZ",
            "Gürcistan": "GE",
            "Kıbrıs": "CY",
            "Özbekistan": "UZ",
        }[feature["country"]]
        apply_category(Categories.RESTAURANT, item)
        yield item

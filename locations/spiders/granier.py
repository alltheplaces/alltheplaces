from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

COUNTRIES = {
    "Andorra": "AD",
    "Costa Rica": "CR",
    "Estados Unidos": "US",
    "Panamá": "PA",
    "Reino Unido": "GB",
    "República Dominicana": "DO",
    "Venezuela": "VE",
}


class GranierSpider(JSONBlobSpider):
    name = "granier"
    item_attributes = {"brand": "Granier", "brand_wikidata": "Q102311169"}
    start_urls = ["https://pansgranier.com/wp-content/themes/granier/shopsArray.json"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def post_process_item(self, item: Feature, response: Response, location: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = location["name"]
        item["street_address"] = item.pop("name")
        if country := location.get("country"):
            item["country"] = COUNTRIES[country]
            item["state"] = None
        else:
            item["country"] = "ES"
            item["state"] = location["province"]
        apply_category(Categories.SHOP_BAKERY, item)
        yield item

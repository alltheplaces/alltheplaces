from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storeify import StoreifySpider


class HimalayaOpticalINSpider(StoreifySpider):
    name = "himalaya_optical_in"
    item_attributes = {"name": "Himalaya Optical", "brand": "Himalaya Optical"}
    api_key = "himalaya-optical.myshopify.com"
    domain = "https://himalayaoptical.com"
    # Localities and malls which the source gives as the city
    cities = {
        "Ashok Nagar": "Udaipur",
        "M. I. Road": "Jaipur",
        "Mall Of Dehradun": "Dehradun",
        "Ratanada": "Jodhpur",
        "Z-Square Mall": "Kanpur",
    }

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").split(" ", 2)[-1].removeprefix("- ")
        item["city"] = self.cities.get(item["city"], item["city"])
        if feature["properties"]["thumbnail"].startswith("/"):
            item["image"] = "https://sl.storeify.app" + feature["properties"]["thumbnail"]
        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item

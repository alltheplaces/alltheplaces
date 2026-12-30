from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature


class PostnetZASpider(Spider):
    name = "postnet_za"
    item_attributes = {"brand": "PostNet", "brand_wikidata": "Q7233611"}
    start_urls = ["https://www.postnet.co.za/cart_store-json_list/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json():
            item = Feature()
            item["ref"] = location["code"]
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            item["branch"] = location["store_name"]
            item["street_address"] = location["physical_address"]
            item["city"] = location["town"]
            item["state"] = location["region"]
            item["postcode"] = location["postal_code"]
            # A second number is either complete or just the last digits, as in "021 982 2880/1".
            item["phone"] = "; ".join(phone for phone in location["telephone"].split("/") if len(phone.strip()) > 9)
            item["email"] = location["email"]
            item["website"] = "https://www.postnet.co.za/stores/{}/{}".format(location["tag_name"], location["code"])

            apply_yes_no(Extras.DELIVERY, item, location["delivery_to_door"])
            apply_category(Categories.POST_OFFICE, item)

            yield item

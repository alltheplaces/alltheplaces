from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

STORE_PAGES = {
    "www.motonet.fi": "https://www.motonet.fi/tavaratalot/{}?id={}",
    "www.motonet.se": "https://www.motonet.se/varuhus/{}?id={}",
    "www.motonet.ee": "https://www.motonet.ee/et/kaubamajad/{}?id={}",
}


class MotonetSpider(JSONBlobSpider):
    name = "motonet"
    item_attributes = {"brand": "Motonet", "brand_wikidata": "Q11883287"}
    start_urls = [
        "https://www.motonet.fi/api/location/store/all",
        "https://www.motonet.ee/api/location/store/all",
        "https://www.motonet.se/api/location/store/all",
    ]
    locations_key = "stores"
    name_is_branch = True
    drop_attributes = {"phone"}

    def pre_process_data(self, feature: dict) -> None:
        feature["id"] = feature["location_id"]
        feature["name"] = feature["website_name"]
        address = [a for a in feature["addresses"] if a["type"] == "posti"][0]
        feature["street_address"] = address["streetaddress1"]
        feature["city"] = address["city"]
        feature["postcode"] = address["postalcode"]
        feature["country"] = address["country"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["website"] = STORE_PAGES[response.url.split("/")[2]].format(feature["url_name"], feature["code"])
        oh = OpeningHours()
        for rule in feature["opening_hours"]:
            day = DAYS[rule["day_of_week_id"] - 1]
            if rule["closed"]:
                oh.set_closed(day)
            else:
                oh.add_range(day, rule["opening_hour"], rule["closing_hour"], time_format="%H:%M:%S")
        item["opening_hours"] = oh
        apply_category(Categories.SHOP_CAR_PARTS, item)
        yield item

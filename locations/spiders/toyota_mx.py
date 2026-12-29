from typing import Any, Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.spiders.toyota_au import TOYOTA_SHARED_ATTRIBUTES
from locations.user_agents import BROWSER_DEFAULT


class ToyotaMXSpider(JSONBlobSpider):
    name = "toyota_mx"
    item_attributes = TOYOTA_SHARED_ATTRIBUTES
    start_urls = ["https://www.toyota.mx/graphql/execute.json/tmex/distributorByStates"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def extract_json(self, response: Response) -> list[dict]:
        return [
            dict(store, state=data["state"])
            for data in response.json()["data"]["stateDistributorsList"]["items"]
            for store in data["distributors"]
        ]

    def post_process_item(self, item: Feature, response: Response, feature: dict, **kwargs: Any) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Toyota ")
        item["ref"] = str(feature["dealerCode"] or feature["_path"])
        if abs(feature["longitude"]) > 180:
            item.pop("lat", None)
            item.pop("lon", None)
        item["addr_full"] = feature["address"]["plaintext"]
        item["state"] = feature["state"]
        item["opening_hours"] = OpeningHours()
        for period, days in (("Weekdays", DAYS[:5]), ("Saturday", ["Sa"]), ("Sunday", ["Su"])):
            hours = feature["openingHours" + period]
            if hours == "CERRADO":
                item["opening_hours"].set_closed(days)
            elif hours:
                start, end = hours.replace(".", "").replace(" a ", " - ").split(" - ")
                item["opening_hours"].add_days_range(days, start, end, time_format="%I:%M %p")
        apply_category(Categories.SHOP_CAR, item)
        yield item

from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class IntersportTRSpider(JSONBlobSpider):
    name = "intersport_tr"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    start_urls = ["https://www.intersport.com.tr/stores/"]
    locations_key = "results"

    def post_process_item(self, item: Feature, response: Response, location: dict) -> Iterable[Feature]:
        item["ref"] = location["pk"]
        item["branch"] = item.pop("name").removeprefix("Intersport ")
        item["addr_full"] = location["address"]
        item["city"] = location["township"]["city"]["name"]
        if location["district"]:
            item["postcode"] = location["district"]["postcode"]

        item["opening_hours"] = OpeningHours()
        for day, (open_time, close_time) in zip(DAYS, location["store_hours"]):
            if open_time and close_time:
                item["opening_hours"].add_range(day, open_time, close_time, "%H:%M:%S")

        apply_category(Categories.SHOP_SPORTS, item)
        yield item

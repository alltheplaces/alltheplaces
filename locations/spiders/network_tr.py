from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class NetworkTRSpider(JSONBlobSpider):
    name = "network_tr"
    item_attributes = {"brand": "Network", "brand_wikidata": "Q28736409"}
    start_urls = ["https://www.network.com.tr/Lookup/OfflineStores"]
    locations_key = "Result"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["MAGAZATITLE"]
        item["branch"] = feature["MAGAZATITLE"].replace(" NetWork", "")
        item["addr_full"] = feature["ADRES"]
        item["city"] = feature["IL"]
        if feature["MAGAZATEL"] != "4443662":
            item["phone"] = feature["MAGAZATEL"]
        if hours := feature["WorkingTime"]:
            regular, _, sunday = hours.partition("Pazar günleri")
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(
                DAYS[:6] if sunday else DAYS, *regular.rstrip(", ").replace(" ", "").split("-")
            )
            if sunday:
                item["opening_hours"].add_range("Su", *sunday.strip().split("-"))
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item

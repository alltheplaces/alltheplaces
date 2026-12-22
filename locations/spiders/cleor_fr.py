from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class CleorFRSpider(JSONBlobSpider):
    name = "cleor_fr"
    requires_proxy = True  # Cloudflare blocks datacenter IPs with 403 on the /rest/ endpoint
    custom_settings = {"ROBOTSTXT_OBEY": False}
    start_urls = ["https://www.cleor.com/rest/cart/locate-stores/0"]
    locations_key = "stores"
    name_is_branch = True
    drop_attributes = {"state"}

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if "CLEOR" in feature["name"]:
            item["brand"] = "Cleor"
            item["brand_wikidata"] = "Q128779240"
        oh = OpeningHours()
        for opening in feature["payload"]["openings"]:
            for day_number, day in opening["days"].items():
                day_name = DAYS[int(day_number) - 1]
                if day["time"] == "CLOSE":
                    oh.set_closed(day_name)
                else:
                    open_time, close_time = day["time"].split("-")
                    oh.add_range(day_name, open_time, close_time)
        item["opening_hours"] = oh
        apply_category(Categories.SHOP_JEWELRY, item)
        yield item

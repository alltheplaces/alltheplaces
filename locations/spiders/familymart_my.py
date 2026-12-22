import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class FamilymartMYSpider(JSONBlobSpider):
    name = "familymart_my"
    item_attributes = {"brand": "FamilyMart", "brand_wikidata": "Q11247682"}
    start_urls = ["https://d1b9rei9wqfp7s.cloudfront.net/stores.json"]
    no_refs = True

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        hours = feature.get("operating_hour") or ""
        if hours.lower() == "24 hours":
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
        elif match := re.fullmatch(
            r"(\d{1,2}(?::\d{2})?[AP]M)(?:to|[-–])(\d{1,2}(?::\d{2})?[AP]M)(?:Midnight)?daily",
            hours.replace(" ", ""),
        ):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *match.groups(), time_format=["%I%p", "%I:%M%p"])
        apply_category(Categories.SHOP_CONVENIENCE, item)
        yield item

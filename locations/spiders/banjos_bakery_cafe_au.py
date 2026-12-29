from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class BanjosBakeryCafeAUSpider(JSONBlobSpider):
    name = "banjos_bakery_cafe_au"
    item_attributes = {"brand": "Banjo's Bakery Cafe", "brand_wikidata": "Q105904686"}
    start_urls = ["https://api.btill.app/api/v1/stores"]
    locations_key = "data"
    name_is_branch = True
    drop_attributes = {"email"}

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_days_range(
            DAYS, feature["opening_time"], feature["closing_time"], time_format="%H:%M:%S"
        )
        apply_yes_no(Extras.DELIVERY, item, feature["delivery"] == 1)
        apply_category(Categories.SHOP_BAKERY, item)
        yield item

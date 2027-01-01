from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, PaymentMethods, apply_category, map_payment
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.storefinders.mapion import MapionSpider


class YayoikenJPSpider(MapionSpider):
    name = "yayoiken_jp"
    item_attributes = {"brand": "やよい軒", "brand_wikidata": "Q11280577"}
    allowed_domains = ["lbs.mapion.co.jp"]
    api_group = "yayoiken"
    website_template = "https://store.yayoiken.com/b/yayoiken/info/{}/"

    def post_process_item(self, item: Feature, data: dict, response: Response) -> Iterable[Feature]:
        if "グランドオープン" in data["name"]:  # announced in the name, not open yet
            return
        item["name"] = None
        item["branch"] = data["name"].removeprefix("やよい軒").strip()
        oh = OpeningHours()
        for day, key in zip(DAYS, ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]):
            if start := data.get(f"open_{key}_start1"):
                start = start.zfill(4)
                end = data[f"open_{key}_end1"].zfill(4)
                oh.add_range(day, f"{start[:2]}:{start[2:]}", f"{end[:2]}:{end[2:]}")
        item["opening_hours"] = oh
        for method in data.get("payment", "").split(";"):
            map_payment(item, method, PaymentMethods)
        apply_category(Categories.RESTAURANT, item)

        yield item

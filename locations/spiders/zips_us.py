import re
from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.wp_go_maps import WpGoMapsSpider


class ZipsUSSpider(WpGoMapsSpider):
    name = "zips_us"
    item_attributes = {"brand": "Zip's", "brand_wikidata": "Q28373904"}
    allowed_domains = ["www.zipsdrivein.com"]

    def post_process_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        item.pop("name", None)
        if m := re.search(r"(\(\d{3}\) \d{3}-\d{4}|\d{3}-\d{3}-\d{4})", location["description"]):
            item["phone"] = m.group(1)
        apply_category(Categories.FAST_FOOD, item)
        yield item

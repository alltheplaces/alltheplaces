import re
import unicodedata
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.uberall import UberallSpider


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower().replace("œ", "oe").replace("æ", "ae").replace("’", "'"))
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9']+", "-", text.encode("ascii", "ignore").decode())).strip("-")


class GitemFRSpider(UberallSpider):
    name = "gitem_fr"
    item_attributes = {"brand": "Gitem", "brand_wikidata": "Q3107853"}
    key = "HApGPEEYDCzswWRIKSm93fM1ksOQT3"

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        if item["name"] != "Gitem":
            item["branch"] = item.pop("name")
        if not location["identifier"].isdigit():
            item["extras"]["alt_name"] = location["identifier"]
        if item.get("image"):
            item["image"] = item["image"].replace("thumb_", "")
        item["website"] = (
            f"https://www.gitem.fr/nos-magasins.html/l/{slug(location['city'])}/{slug(location['streetAndNumber'])}/{location['id']}"
        )
        apply_category(Categories.SHOP_ELECTRONICS, item)
        yield item

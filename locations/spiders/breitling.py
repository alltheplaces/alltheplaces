from typing import Iterable

from scrapy.http import JsonRequest

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.yext_search import YextSearchSpider


class BreitlingSpider(YextSearchSpider):
    name = "breitling"
    item_attributes = {"brand": "Breitling", "brand_wikidata": "Q665740"}
    host = "https://store.breitling.com/en"

    def make_request(self, offset: int) -> JsonRequest:
        return JsonRequest(
            url="{}?per={}&offset={}".format(self.host, self.page_size, offset),
            headers={"Accept": "application/json"},
        )

    def parse_item(self, location: dict, item: Feature) -> Iterable[Feature]:
        profile = location["profile"]
        if not {"Boutique", "Flag Ship Boutique"}.intersection(profile.get("c_storeType") or []):
            return

        item["ref"] = profile["meta"]["id"]
        if website := profile.get("c_locatorCTA1"):
            item["website"] = website

        item["branch"] = (
            item.pop("name")
            .removeprefix("BREITLING BOUTIQUE ")
            .removeprefix("ブライトリング ブティック")
            .removeprefix("BREITLING ")
            .removesuffix(" BOUTIQUE")
            .strip()
        )

        apply_category(Categories.SHOP_WATCHES, item)
        yield item

from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class WashHouseJPSpider(CanlySpider):
    name = "wash_house_jp"
    item_attributes = {"brand": "WASHハウス", "brand_wikidata": "Q97279862", "name": "WASHハウス"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/72/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return
        for label in feature["checkBoxLabel"]["checkBoxLabel"]["items"]:
            if label["label"] == "一時閉店中" and label["checked"]:  # temporarily closed
                return
        item["branch"] = (
            feature["nameKanji"].removeprefix("ＷＡＳＨハウス").removeprefix("WASHハウス").strip().removesuffix("店")
        )
        item["website"] = f"https://shop.wash-house.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_LAUNDRY, item)
        item["extras"]["self_service"] = "yes"
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            if cms_item["content"]["keyword"] == "service":
                for service in cms_item["content"]["checkBoxComposite"]["items"]:
                    if service["checked"] and service["text"] in ("駐車場あり", "駐車場なし"):
                        apply_yes_no(Extras.PARKING, item, service["text"] == "駐車場あり")
        yield item

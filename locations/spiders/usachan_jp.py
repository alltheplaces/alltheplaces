from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class UsachanJPSpider(CanlySpider):
    name = "usachan_jp"
    item_attributes = {
        "brand": "うさちゃんクリーニング",
        "brand_wikidata": "Q93641593",
        "name": "うさちゃんクリーニング",
    }
    api_endpoint = "https://api.site.can-ly.com/v2/directories/75/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return
        for label in feature["checkBoxLabel"]["checkBoxLabel"]["items"]:
            if label["label"] == "閉店" and label["checked"]:  # closed
                return
        item["branch"] = feature["nameKanji"].removeprefix("うさちゃんクリーニング").strip().removesuffix("店")
        item["website"] = f"https://shop.usachan.co.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_DRY_CLEANING, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            if cms_item["content"]["keyword"] == "service":
                for service in cms_item["content"]["checkBoxComposite"]["items"]:
                    if not service["checked"]:
                        continue
                    if service["text"] == "修理":  # repairs
                        apply_category(Categories.CRAFT_TAILOR, item)
                    elif service["text"] == "ドライブスルー":
                        apply_yes_no(Extras.DRIVE_THROUGH, item, True)
        yield item

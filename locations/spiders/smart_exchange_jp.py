import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class SmartExchangeJPSpider(CanlySpider):
    name = "smart_exchange_jp"
    item_attributes = {"brand": "Smart Exchange", "brand_wikidata": "Q142435351", "name": "Smart Exchange"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/173/shops/search"
    # Every machine lists the company's customer support number.
    drop_attributes = {"phone"}

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return

        item["branch"] = feature["nameKanji"].removeprefix("外貨両替機 SMART EXCHANGE ")
        item["website"] = f"https://map.smartexchange.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.BUREAU_DE_CHANGE, item)
        apply_yes_no(Extras.SELF_SERVICE, item, True)
        # The machines take the listed currencies and pay out yen.
        item["extras"]["currency:JPY"] = "yes"
        item["extras"]["currency:others"] = "no"
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            if content["title"] == "店舗名（英語）":
                item["extras"]["branch:en"] = content["textArea"]["items"][0]["text"]
            elif content["title"].startswith("外貨 → 日本円"):
                for currency in content["checkBoxComposite"]["items"]:
                    if currency["checked"]:
                        # e.g. "アメリカドル（USD）"
                        code = re.search(r"（([A-Z]{3})）", currency["text"]).group(1)
                        item["extras"][f"currency:{code}"] = "yes"
        yield item

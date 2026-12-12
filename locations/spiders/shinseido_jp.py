from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, Sells, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

CATEGORIES = {"調剤薬局": Categories.PHARMACY, "ドラッグストア": Categories.SHOP_CHEMIST}
FLAGS = {
    "フリーWi-Fi": Extras.WIFI,
    "車椅子トイレ": Extras.TOILETS_WHEELCHAIR,
    "多目的トイレ": Extras.TOILETS_WHEELCHAIR,
    "車椅子対応": Extras.WHEELCHAIR,
    "駐車場": Extras.PARKING,
    "給水サービス": "drinking_water:refill",
    "酒類": Sells.ALCOHOL,
    "Uber Eats": Extras.DELIVERY,
    "在宅訪問": Extras.DELIVERY,
}


class ShinseidoJPSpider(CanlySpider):
    name = "shinseido_jp"
    api_endpoint = "https://api.site.can-ly.com/v2/directories/158/shops/search"
    item_attributes = {"operator": "新生堂薬局"}

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return
        item["name"] = feature["nameKanji"]
        item["website"] = f"https://map.sinseido-co.jp/detail/{feature['storeCode']}/"
        apply_category(CATEGORIES[feature["brand"]["name"]], item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            component = content["componentName"]
            if component not in ("checkBoxComposite", "checkBoxOnOffLabel"):
                continue
            label_key = "text" if component == "checkBoxComposite" else "label"
            for flag in content[component]["items"]:
                if flag["checked"] and (tag := FLAGS.get(flag[label_key])):
                    apply_yes_no(tag, item, True)
        yield item

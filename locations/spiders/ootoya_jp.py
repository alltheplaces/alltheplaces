from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class OotoyaJPSpider(CanlySpider):
    name = "ootoya_jp"
    item_attributes = {"brand": "大戸屋", "brand_wikidata": "Q11435522"}
    brand_key = "522"

    ATTRIBUTES = {
        "エレベーターあり": Extras.ELEVATOR,
        "無料Wi-Fiあり": Extras.WIFI,
        "セルフレジ": Extras.SELF_CHECKOUT,
        "朝食あり": Extras.BREAKFAST,
    }

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        # The Canly directory is global; this spider covers Japan only.
        if not (24 < float(feature["latitude"]) < 46 and 122 < float(feature["longitude"]) < 146.5):
            return

        item["branch"] = feature["nameKanji"].removeprefix("大戸屋").strip().removeprefix("ごはん処").strip()
        item["website"] = f"https://store.ootoya.com/detail/{feature['storeCode']}"

        apply_category(Categories.RESTAURANT, item)

        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for component in cms_item_values:
            content = component["content"]
            if content["componentName"] != "checkBoxIconText":
                continue
            for facility in content["checkBoxIconText"]["items"]:
                if not facility["checked"]:
                    continue
                if facility["label"] == "禁煙":
                    apply_yes_no(Extras.SMOKING, item, False, False)
                elif attribute := self.ATTRIBUTES.get(facility["label"]):
                    apply_yes_no(attribute, item, True)

        yield item

from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class VisionMeganeJPSpider(CanlySpider):
    name = "vision_megane_jp"
    item_attributes = {"brand": "ビジョンメガネ", "brand_wikidata": "Q11330618", "name": "ビジョンメガネ"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/106/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return
        if feature["nameKanji"].startswith("eyevory by ビジョンメガネ"):
            item["name"] = "eyevory by ビジョンメガネ"
        item["branch"] = feature["nameKanji"].split(" ")[-1].removesuffix("店")
        item["website"] = f"https://shop.vision-megane.co.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            if cms_item["content"]["keyword"] == "facility":
                for facility in cms_item["content"]["checkBoxOnOffLabel"]["items"]:
                    if facility["label"] == "駐車場あり" and facility["checked"]:
                        apply_yes_no(Extras.PARKING, item, True)
        yield item

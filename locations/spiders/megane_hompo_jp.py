import json
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class MeganeHompoJPSpider(CanlySpider):
    name = "megane_hompo_jp"
    item_attributes = {"name": "メガネ本舗", "brand": "メガネ本舗", "brand_wikidata": "Q11343509"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/45/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature.get("openStatus") != "IS_ALREADY_OPEN":
            return

        item["branch"] = (
            feature["nameKanji"].removeprefix("聴こえの相談室・補聴器 ").removeprefix("メガネ本舗").strip(" 　")
        )
        item["website"] = f"https://stores.meganehompo.com/detail/{feature['storeCode']}/"

        apply_category(Categories.SHOP_OPTICIAN, item)

        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item.get("content", {})
            if content.get("keyword") == "equipment":
                for equipment in content.get("checkBoxOnOffLabel", {}).get("items", []):
                    if not equipment.get("checked"):
                        continue
                    if equipment.get("label") == "駐車場":  # Car parking
                        apply_yes_no(Extras.PARKING, item, True)
                    elif equipment.get("label") == "キッズルーム":  # Kids room
                        apply_yes_no(Extras.KIDS_AREA, item, True)

        if script := response.xpath('//script[@id="__NEXT_DATA__"]/text()').get():
            if place_id := json.loads(script)["props"]["pageProps"]["shop"].get("placeId"):
                item["extras"]["ref:google:place_id"] = place_id

        yield item

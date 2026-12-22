import json
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class KushikatsuTanakaJPSpider(CanlySpider):
    name = "kushikatsu_tanaka_jp"
    item_attributes = {"brand": "串カツ田中", "brand_wikidata": "Q27017115"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/49/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature.get("openStatus") != "IS_ALREADY_OPEN":
            return

        # Two stores opening 2026-12-10 carry an opening-soon suffix in their name; it is not part of the branch name
        item["branch"] = feature["nameKanji"].removeprefix("串カツ田中").strip(" 　").split("（")[0]
        item["website"] = f"https://restaurant.kushi-tanaka.com/detail/{feature['storeCode']}/"

        apply_category(Categories.PUB, item)

        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item.get("content", {})
            if content.get("keyword") == "Service":
                for service in content.get("checkBoxOnOffLabel", {}).get("items", []):
                    if not service.get("checked"):
                        continue
                    if service.get("label") == "喫煙ブース":  # Smoking booth
                        apply_yes_no(Extras.SMOKING_AREA, item, True)
                    elif service.get("label") == "子供用イス":  # High chair
                        apply_yes_no(Extras.HIGH_CHAIR, item, True)
                    elif service.get("label") == "駐車場":  # Car parking
                        apply_yes_no(Extras.PARKING, item, True)
                    elif service.get("label") == "無料Wi-Fi":  # Free Wi-Fi
                        apply_yes_no(Extras.WIFI, item, True)
                    elif service.get("label") == "ペット可":  # Pets allowed
                        apply_yes_no(Extras.PETS_ALLOWED, item, True)
                    elif service.get("label") == "ランチメニュー":  # Lunch menu
                        apply_yes_no(Extras.LUNCH, item, True)

        if script := response.xpath('//script[@id="__NEXT_DATA__"]/text()').get():
            if place_id := json.loads(script)["props"]["pageProps"]["shop"].get("placeId"):
                item["extras"]["ref:google:place_id"] = place_id

        yield item

from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class HibiyaKadanJPSpider(CanlySpider):
    name = "hibiya_kadan_jp"
    item_attributes = {"brand": "日比谷花壇", "brand_wikidata": "Q11509588"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/40/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature.get("openStatus") != "IS_ALREADY_OPEN":
            return

        # Sibling fascias in the same directory keep their fascia as the item name.
        name = feature["nameKanji"]
        for fascia in (
            "Hibiya-Kadan Style",
            "WONDER FLOWER",
            "THE PREXURY HIBIYA KADAN",
            "Odakyu OX Flower with Hibiya-Kadan Style",
        ):
            if name.startswith(fascia):
                item["name"] = fascia
                item["branch"] = name.removeprefix(fascia).strip(" 　")
                break
        else:
            item["branch"] = name.removeprefix("日比谷花壇").strip(" 　")
        item["website"] = f"https://shop.hibiyakadan.com/detail/{feature['storeCode']}/"

        apply_category(Categories.SHOP_FLORIST, item)

        yield item

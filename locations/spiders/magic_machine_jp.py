from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class MagicMachineJPSpider(CanlySpider):
    name = "magic_machine_jp"
    item_attributes = {"brand": "マジックミシン", "brand_wikidata": "Q96186506"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/147/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return

        item["branch"] = feature["nameKanji"].removeprefix("マジックミシン").strip()
        item.pop("name", None)
        item["website"] = f"https://shop.magicmachine-rs.com/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_TAILOR, item)

        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item.get("content", {})
            if content.get("keyword") == "facility":
                for facility in content.get("checkBoxOnOffLabel", {}).get("items", []):
                    if facility.get("checked") and facility.get("label") == "駐車場あり":  # Parking available
                        apply_yes_no(Extras.PARKING, item, True)

        yield item

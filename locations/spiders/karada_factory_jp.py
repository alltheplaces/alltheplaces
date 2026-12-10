from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class KaradaFactoryJPSpider(CanlySpider):
    name = "karada_factory_jp"
    item_attributes = {"brand": "カラダファクトリー", "brand_wikidata": "Q87833239"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/54/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["brand"]["id"] != 1284:  # Directory also lists sibling Factory Japan formats
            return

        item["branch"] = feature["nameKanji"].removeprefix("カラダファクトリー").strip()
        item.pop("name", None)
        item["website"] = f"https://salon.karada39.com/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_MASSAGE, item)

        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item.get("content", {})
            if content.get("keyword") == "service":
                for service in content.get("checkBoxComposite", {}).get("items", []):
                    if service.get("checked") and service.get("text") == "駐車場あり":  # Parking available
                        apply_yes_no(Extras.PARKING, item, True)

        yield item

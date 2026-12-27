from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.storefinders.canly import CanlySpider


class AoyamaTailorJPSpider(CanlySpider):
    name = "aoyama_tailor_jp"
    item_attributes = {"brand": "洋服の青山", "brand_wikidata": "Q11661241"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/35/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature.get("openStatus") != "IS_ALREADY_OPEN":
            return

        item["branch"] = feature["nameKanji"].removeprefix("洋服の青山").strip(" 　")
        if kana := feature.get("nameKana"):
            item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(kana.removeprefix("ヨウフクノアオヤマ").strip(" 　"))
        item["website"] = f"https://stores.y-aoyama.jp/detail/{feature['storeCode']}/"

        apply_category(Categories.SHOP_CLOTHES, item)

        yield item

from typing import Iterable

from scrapy.http import TextResponse

from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class ZoffJPSpider(CanlySpider):
    name = "zoff_jp"
    item_attributes = {"brand": "ゾフ", "brand_wikidata": "Q11255932"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/162/shops/search"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # Other concepts (AGREE CULTURE, Zolita) and placeholder entries such as "（仮）Zoff ●●店" are skipped
        if feature["openStatus"] != "IS_ALREADY_OPEN" or not feature["nameKanji"].startswith("Zoff"):
            return
        item["branch"] = feature["nameKanji"].removeprefix("Zoff").strip()
        item["website"] = f"https://www.zoff.co.jp/shop/store/{feature['storeCode']}"
        yield item

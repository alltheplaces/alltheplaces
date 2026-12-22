from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class SparkJPSpider(CanlySpider):
    name = "spark_jp"
    item_attributes = {"brand": "スパーク", "brand_wikidata": "Q11312720", "name": "スパーク"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/107/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["nameKanji"].endswith(("本部・商品部", "物流センター")):
            return
        item["branch"] = feature["nameKanji"].removeprefix("スパーク").strip().removesuffix("店")
        item["website"] = f"https://store.spark-net.co.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

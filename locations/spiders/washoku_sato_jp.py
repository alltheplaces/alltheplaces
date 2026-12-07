from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class WashokuSatoJPSpider(CanlySpider):
    name = "washoku_sato_jp"
    item_attributes = {"brand": "和食さと", "brand_wikidata": "Q11418245"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/9/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["brand"]["name"] != "和食さと":
            return  # directory also lists overseas SATO DON (TH) and Washoku SATO eat and go (ID) stores

        item["branch"] = feature["nameKanji"].removeprefix("和食さと").strip(" 　")
        item["website"] = f"https://store.srsholdings.com/sato/detail/{feature['storeCode']}/"

        apply_category(Categories.RESTAURANT, item)

        yield item

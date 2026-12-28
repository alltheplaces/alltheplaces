from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storeify import StoreifySpider


class KhoslaElectronicsINSpider(StoreifySpider):
    name = "khosla_electronics_in"
    item_attributes = {"name": "Khosla Electronics", "brand": "Khosla Electronics", "brand_wikidata": "Q142449914"}
    api_key = "nw80wu-pj.myshopify.com"
    domain = "https://www.khoslaonline.com"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        if feature["properties"]["id"] == 4888856:
            # Tobin Road: the source publishes coordinates in the USA for this Kolkata store
            item["lat"] = None
            item["lon"] = None
        apply_category(Categories.SHOP_ELECTRONICS, item)
        yield item

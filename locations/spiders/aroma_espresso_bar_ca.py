from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class AromaEspressoBarCASpider(AgileStoreLocatorSpider):
    name = "aroma_espresso_bar_ca"
    item_attributes = {"brand": "Aroma Espresso Bar", "brand_wikidata": "Q2909872"}
    allowed_domains = ["www.aromaespressobar.ca"]
    drop_attributes = {"website"}

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        item["extras"]["ref:google:place_id"] = feature["google_place_id"]
        apply_category(Categories.CAFE, item)
        yield item

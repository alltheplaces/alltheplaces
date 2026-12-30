import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class EconsaveMYSpider(AgileStoreLocatorSpider):
    item_attributes = {"brand": "Econsave", "brand_wikidata": "Q61776608"}
    name = "econsave_my"
    allowed_domains = ["econsave.com.my"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # Stores with several numbers separate them with whitespace only.
        item["phone"] = re.sub(r"\s+(?=0\d+-)", "; ", feature["phone"])
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

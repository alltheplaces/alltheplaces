import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.utils.url import add_http_if_no_scheme

from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class FusslATDESpider(AgileStoreLocatorSpider):
    name = "fussl_at_de"
    item_attributes = {
        "brand_wikidata": "Q24266366",
        "brand": "Fussl",
    }
    allowed_domains = [
        "www.fussl.at",
    ]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # Strip holiday notes such as "(8.12.2026 GESCHLOSSEN)" or "(24.12. bis 13 Uhr geöffnet)"
        item["name"] = re.sub(r"\s*\([^)]*\d{1,2}\.\d{1,2}\.[^)]*\)", "", item["name"])
        if website := item.get("website"):
            item["website"] = add_http_if_no_scheme(website)
        yield item

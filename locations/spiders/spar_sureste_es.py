from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.spiders.spar_aspiag import SPAR_SHARED_ATTRIBUTES
from locations.spiders.spar_gran_canaria_es import SPAR_STORE_FORMATS


class SparSuresteESSpider(JSONBlobSpider):
    # SPAR stores in Spain are split into different regions, each with its own site/locator (see https://spar.es/supermercados-spar/).
    # This spider covers Sureste region of Spain only.
    name = "spar_sureste_es"
    item_attributes = SPAR_SHARED_ATTRIBUTES
    start_urls = ["https://sparsureste.es/wp-json/wpgmza/v1/features/"]
    locations_key = "markers"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        title = feature.get("title") or ""
        if not title or "SPAR" not in title.upper():
            return
        address = feature.get("address") or ""
        item["addr_full"] = (
            address if any(c.isalpha() for c in address) else None
        )  # address is sometimes just coordinates

        for store_type in SPAR_STORE_FORMATS:
            if store_type in title.upper():
                item["name"], category = SPAR_STORE_FORMATS[store_type]
                apply_category(category, item)
                break

        yield item

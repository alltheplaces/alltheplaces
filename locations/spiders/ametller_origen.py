from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.uberall import UberallSpider


class AmetllerOrigenSpider(UberallSpider):
    name = "ametller_origen"
    item_attributes = {"brand": "Ametller Origen", "brand_wikidata": "Q20106290"}
    business_id_filter = 2320103  # Stores only; 2293051 is customer parking
    drop_attributes = {"image", "website"}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(url="https://www.ametllerorigen.com/api/uberall/locations/all")

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        if item["ref"] == "290B":  # Fresc & Go cafe counter inside store 290
            return
        item["name"] = "Ametller Origen"
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

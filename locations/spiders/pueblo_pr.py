from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.elfsight import ElfsightSpider


class PuebloPRSpider(ElfsightSpider):
    name = "pueblo_pr"
    item_attributes = {"brand": "Pueblo", "brand_wikidata": "Q7258464"}
    host = "core.service.elfsight.com"
    api_key = "cf19e95f-dbcc-4213-a471-329628e371f9"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SUPERMARKET, item)
        item["branch"] = item.pop("name").removeprefix("Supermercado Pueblo ")
        yield item

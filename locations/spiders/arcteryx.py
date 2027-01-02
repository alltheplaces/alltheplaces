from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.locally import LocallySpider


class ArcteryxSpider(LocallySpider):
    name = "arcteryx"
    item_attributes = {"name": "Arc'teryx", "brand": "Arc'teryx", "brand_wikidata": "Q3271455"}
    company_id = 31
    categories = ["brandstore", "FO", "mountain"]

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").replace("’", "'").strip().removeprefix("Arc'teryx").strip(" –")
        item["street_address"] = item.pop("addr_full")
        if item["city"] in ("Hong Kong", "Macau"):
            # Listed as CN, the pipeline finds HK and MO from the coordinates.
            item.pop("country")
        if slug := location["slug"]:
            item["website"] = f"https://stores.arcteryx.com/{slug}"
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item

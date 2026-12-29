from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature, set_closed
from locations.storefinders.storemapper import StoremapperSpider


class BevillesJewellersAUSpider(StoremapperSpider):
    name = "bevilles_jewellers_au"
    item_attributes = {
        "brand": "Bevilles Jewellers",
        "brand_wikidata": "Q117837188",
    }
    company_id = "6228-PrY5oOMdoR6HaxUt"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        item["name"] = item["name"].replace(" | ", " ")
        if " CLOSED NOW " in item["name"]:
            item["name"] = item["name"].partition(" CLOSED NOW ")[0]
            set_closed(item)
        item["branch"] = item.pop("name").removeprefix("Bevilles Jewellers ").removeprefix("Bevilles ")
        apply_category(Categories.SHOP_JEWELRY, item)
        yield item

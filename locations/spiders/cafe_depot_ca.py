from typing import Iterable

from parsel import Selector

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.super_store_finder import SuperStoreFinderSpider


class CafeDepotCASpider(SuperStoreFinderSpider):
    name = "cafe_depot_ca"
    item_attributes = {"brand": "Café Dépôt", "brand_wikidata": "Q64924449"}
    allowed_domains = ["cafedepot.com"]

    def parse_item(self, item: Feature, location: Selector) -> Iterable[Feature]:
        item["website"] = location.xpath("./exturl/text()").get()
        item["name"] = item["name"].replace("\xa0", " ")
        for sub_brand in ("Café Dépôt Express", "Café Dépôt Gelato"):
            if item["name"].startswith(sub_brand):
                item["branch"] = item["name"].removeprefix(sub_brand).strip("- ")
                item["name"] = sub_brand
                break
        else:
            item["branch"] = item.pop("name").removeprefix("Café Dépôt").removeprefix("Café dépôt").strip("- ")
        apply_category(Categories.CAFE, item)
        yield item

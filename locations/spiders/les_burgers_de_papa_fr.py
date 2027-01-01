from typing import Iterable

from parsel import Selector

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.super_store_finder import SuperStoreFinderSpider


class LesBurgersDePapaFRSpider(SuperStoreFinderSpider):
    name = "les_burgers_de_papa_fr"
    item_attributes = {"brand": "Les Burgers de Papa", "brand_wikidata": "Q111059493"}
    allowed_domains = ["restaurants.lesburgersdepapa.fr"]

    def parse_item(self, item: Feature, location: Selector) -> Iterable[Feature]:
        item["website"] = location.xpath("./exturl/text()").get()
        item["branch"] = item.pop("name").removeprefix("Les Burgers de Papa").strip()
        apply_category(Categories.FAST_FOOD, item)
        yield item

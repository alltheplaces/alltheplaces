from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.woosmap import WoosmapSpider


class MonoprixFRSpider(WoosmapSpider):
    name = "monoprix_fr"
    item_attributes = {"brand": "Monoprix", "brand_wikidata": "Q3321241"}
    key = "woos-ef21433b-45e1-3752-851f-6653279c035a"
    origin = "https://www.monoprix.fr"

    def parse_item(self, item: Feature, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

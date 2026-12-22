from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storerocket import StoreRocketSpider


class MapcoUSSpider(StoreRocketSpider):
    name = "mapco_us"
    storerocket_id = "5Z4wZoKpPd"
    item_attributes = {"brand": "Mapco", "brand_wikidata": "Q107589462"}

    def parse_item(self, item: Feature, location: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.FUEL_STATION, item)
        yield item

from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.wp_go_maps import WpGoMapsSpider


class SonicCASpider(WpGoMapsSpider):
    name = "sonic_ca"
    item_attributes = {"brand": "Sonic", "brand_wikidata": "Q118669677"}
    allowed_domains = ["energiesonic.com"]

    def post_process_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.FUEL_STATION, item)
        yield item

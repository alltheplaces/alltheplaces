import re
from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.wp_go_maps import WpGoMapsSpider


class LaMieDePainFRSpider(WpGoMapsSpider):
    name = "la_mie_de_pain_fr"
    item_attributes = {"brand": "La Mie de Pain", "brand_wikidata": "Q136914714", "name": "La Mie de Pain"}
    allowed_domains = ["www.lamiedepain-boulangerie.fr"]
    map_id = 6

    def post_process_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        item["branch"] = re.sub(r"^La Mie (de )?Pain\s*-?\s*", "", item.pop("name"))
        # Some pins have their coordinates in place of an address
        if re.fullmatch(r"[-\d.]+,\s*[-\d.]+", item["addr_full"]):
            item["addr_full"] = None
        if location["link"]:
            # A few shops have a second pin linking to the same page
            item["ref"] = item["website"] = location["link"]
        apply_category(Categories.SHOP_BAKERY, item)
        yield item

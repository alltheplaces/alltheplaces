from typing import Iterable

from locations.items import Feature, set_planned
from locations.storefinders.storemapper import StoremapperSpider


class WetzelsPretzelsCAUSSpider(StoremapperSpider):
    name = "wetzels_pretzels_ca_us"
    item_attributes = {"brand": "Wetzel's Pretzels", "brand_wikidata": "Q7990205"}
    company_id = "13346"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        if item["name"].endswith(" (Coming Soon)"):
            item["name"] = item["name"].removesuffix(" (Coming Soon)")
            set_planned(item)
        yield item

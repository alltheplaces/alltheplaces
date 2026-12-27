from typing import Iterable

from parsel import Selector

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.lighthouse import LighthouseSpider


class EkoMESpider(LighthouseSpider):
    name = "eko_me"
    item_attributes = {"brand": "EKO", "brand_wikidata": "Q111604689"}
    allowed_domains = ["www.jugopetrol.co.me"]
    start_urls = ["https://www.jugopetrol.co.me/stanice/prona-i-stanicu/"]

    def parse_item(self, item: Feature, location: Selector) -> Iterable[Feature]:
        apply_category(Categories.FUEL_STATION, item)
        item["branch"] = item.pop("name")
        yield item

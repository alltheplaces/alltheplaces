from typing import Iterable

from parsel import Selector

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.lighthouse import LighthouseSpider


class EkoRSSpider(LighthouseSpider):
    name = "eko_rs"
    item_attributes = {"brand": "EKO", "brand_wikidata": "Q111604683"}
    allowed_domains = ["www.ekoserbia.com"]
    start_urls = ["https://www.ekoserbia.com/benzinske-stanice/find-a-station/"]

    def parse_item(self, item: Feature, location: Selector) -> Iterable[Feature]:
        apply_category(Categories.FUEL_STATION, item)
        yield item

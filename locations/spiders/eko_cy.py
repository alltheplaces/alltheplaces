from typing import Iterable

from parsel import Selector

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.lighthouse import LighthouseSpider


class EkoCYSpider(LighthouseSpider):
    name = "eko_cy"
    item_attributes = {"brand": "EKO", "brand_wikidata": "Q111604705"}
    allowed_domains = ["www.eko.com.cy"]
    start_urls = ["https://www.eko.com.cy/pratiria/katastimata/"]

    def parse_item(self, item: Feature, location: Selector) -> Iterable[Feature]:
        apply_category(Categories.FUEL_STATION, item)
        yield item

from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MizzonisPizzaIESpider(StructuredDataSpider):
    name = "mizzonis_pizza_ie"
    item_attributes = {"brand": "Mizzoni's Pizza", "brand_wikidata": "Q113637632"}
    start_urls = ["https://mizzoni.ie/our-locations/"]
    wanted_types = ["Restaurant"]
    search_for_email = False
    search_for_phone = False
    search_for_image = False

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Mizzoni's Pizza ")
        apply_category(Categories.FAST_FOOD, item)
        yield item

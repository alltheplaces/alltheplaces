from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.elfsight import ElfsightSpider


class MesonSandwichesSpider(ElfsightSpider):
    name = "meson_sandwiches"
    item_attributes = {"brand": "Meson Sandwiches", "brand_wikidata": "Q5351585"}
    start_urls = ["https://www.elmesonsandwiches.com/restaurantes/"]
    no_refs = True
    name_is_branch = True

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if item["branch"] == "Oficinas Administrativas y Centro de Distribución":
            return
        apply_category(Categories.FAST_FOOD, item)
        yield item

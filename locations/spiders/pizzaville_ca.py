from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class PizzavilleCASpider(SitemapSpider, StructuredDataSpider):
    name = "pizzaville_ca"
    item_attributes = {"brand": "Pizzaville", "brand_wikidata": "Q113001369"}
    sitemap_urls = ["https://www.pizzaville.ca/robots.txt"]
    sitemap_rules = [(r"/store/", "parse")]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Pizzaville ")
        item["image"] = None
        if "736-3636" in (ld_data.get("telephone") or ""):
            item["phone"] = None
        apply_category(Categories.FAST_FOOD, item)
        yield item

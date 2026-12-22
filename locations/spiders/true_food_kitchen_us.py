from collections.abc import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class TrueFoodKitchenUSSpider(SitemapSpider, StructuredDataSpider):
    name = "true_food_kitchen_us"
    item_attributes = {"brand": "True Food Kitchen", "brand_wikidata": "Q113488682"}
    sitemap_urls = ["https://www.truefoodkitchen.com/robots.txt"]
    sitemap_rules = [(r"/locations/[^/]+/$", "parse_sd")]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        branch = item.pop("name").removeprefix("True Food Kitchen ").split(" &#8211; ")[0].split(" – ")[0]
        if branch != item["city"]:
            item["branch"] = branch

        apply_category(Categories.RESTAURANT, item)

        yield item

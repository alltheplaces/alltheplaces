import re
from typing import Any

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MattoEspressoUSSpider(SitemapSpider, StructuredDataSpider):
    name = "matto_espresso_us"
    item_attributes = {"brand": "Matto Espresso", "brand_wikidata": "Q122209496"}
    sitemap_urls = ["https://www.matto.com/robots.txt"]
    sitemap_rules = [(r"/locations/[^/]+$", "parse_sd")]
    wanted_types = ["CafeOrCoffeeShop"]
    drop_attributes = {"phone", "image", "email"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> None:
        if item.get("name"):
            item["branch"] = re.sub(r"^Matto Espresso at ", "", item.pop("name"))
        apply_category(Categories.CAFE, item)
        yield item

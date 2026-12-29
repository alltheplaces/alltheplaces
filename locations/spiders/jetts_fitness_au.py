from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class JettsFitnessAUSpider(SitemapSpider, StructuredDataSpider):
    name = "jetts_fitness_au"
    item_attributes = {"brand": "Jetts Fitness", "brand_wikidata": "Q24185346"}
    sitemap_urls = ["https://www.jetts.com.au/robots.txt"]
    sitemap_rules = [(r"/gyms/[^/]+$", "parse_sd")]
    wanted_types = ["LocalBusiness"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Jetts").strip("- ")
        if has_map := ld_data.get("hasMap"):
            if "place_id:" in has_map:
                item["extras"]["ref:google:place_id"] = has_map.split("place_id:")[-1]
        apply_category(Categories.GYM, item)
        yield item

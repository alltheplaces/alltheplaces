from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ShowmarsUSSpider(SitemapSpider, StructuredDataSpider):
    name = "showmars_us"
    item_attributes = {"brand": "Showmars", "brand_wikidata": "Q7503275"}
    sitemap_urls = ["https://showmars.com/robots.txt"]
    sitemap_rules = [(r"/locations/[^/]+/$", "parse_sd")]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Showmars").strip("- ")
        if item["branch"] == item.get("city"):
            item.pop("branch")
        apply_category(Categories.RESTAURANT, item)
        yield item

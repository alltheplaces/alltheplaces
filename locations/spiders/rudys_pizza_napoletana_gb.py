from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class RudysPizzaNapoletanaGBSpider(SitemapSpider, StructuredDataSpider):
    name = "rudys_pizza_napoletana_gb"
    item_attributes = {"brand": "Rudy's Pizza Napoletana", "brand_wikidata": "Q123171933"}
    sitemap_urls = ["https://www.rudyspizza.co.uk/location-sitemap.xml"]
    sitemap_rules = [(r"/location/[^/]+/$", "parse_sd")]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if ld_data.get("@id", "").endswith("#organization"):
            return
        item["branch"] = (
            item.pop("name").removeprefix("Rudy's Pizza on ").removeprefix("Rudy's Pizza ").removeprefix("Rudy's ")
        )
        apply_category(Categories.RESTAURANT, item)
        yield item

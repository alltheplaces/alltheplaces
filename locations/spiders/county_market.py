from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class CountyMarketSpider(SitemapSpider, StructuredDataSpider):
    name = "county_market"
    item_attributes = {"brand": "County Market", "brand_wikidata": "Q5177716"}
    sitemap_urls = ["https://www.mycountymarket.com/sitemap.xml"]
    sitemap_follow = ["store-sitemap"]
    sitemap_rules = [("/locations/", "parse_sd")]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("County Market ")
        item["name"] = self.item_attributes["brand"]
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

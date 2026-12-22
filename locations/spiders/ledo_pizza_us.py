from collections.abc import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class LedoPizzaUSSpider(SitemapSpider, StructuredDataSpider):
    name = "ledo_pizza_us"
    item_attributes = {"brand": "Ledo Pizza", "brand_wikidata": "Q6512734"}
    sitemap_urls = ["https://ledopizza.com/robots.txt"]
    sitemap_follow = ["store-sitemap"]
    sitemap_rules = [(r"/store/((?!coming-soon-)[^/]+)/$", "parse_sd")]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if "@id" not in ld_data and '"@type":"Restaurant","@id"' in response.text:
            return
        if item.get("name"):
            item["branch"] = item.pop("name").removeprefix("Ledo Pizza").strip("- ")
        if not item.get("lat"):
            item["lat"] = response.xpath('//meta[@itemprop="latitude"]/@content').get()
            item["lon"] = response.xpath('//meta[@itemprop="longitude"]/@content').get()
        item.pop("image", None)
        apply_category(Categories.RESTAURANT, item)
        yield item

from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class UrbanPlatesUSSpider(SitemapSpider, StructuredDataSpider):
    name = "urban_plates_us"
    item_attributes = {"brand": "Urban Plates", "brand_wikidata": "Q96413021"}
    sitemap_urls = ["https://urbanplates.com/sitemap.xml"]
    sitemap_rules = [(r"/locations/[^/]+/$", "parse_sd")]

    def pre_process_data(self, ld_data: dict, **kwargs: Any) -> None:
        ld_data.pop("name", None)

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item.pop("email", None)
        item["ref"] = response.xpath("//@data-store-id").get()
        item["branch"] = response.xpath('//h1[@class="locationsInfoDetailsStoreName"]/text()').get()
        apply_category(Categories.FAST_FOOD, item)
        yield item

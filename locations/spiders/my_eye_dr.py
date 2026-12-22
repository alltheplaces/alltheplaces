from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MyEyeDrSpider(SitemapSpider, StructuredDataSpider):
    name = "my_eye_dr"
    item_attributes = {"brand": "MyEyeDr.", "brand_wikidata": "Q117864710"}
    sitemap_urls = [
        "https://www.myeyedr.com/robots.txt",
    ]
    sitemap_rules = [(r"/locations/[a-z]{2}/[^/]+/[^/]+", "parse_sd")]
    drop_attributes = {"facebook"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["website"] = response.url
        item["name"] = item["name"].split(",")[0].strip()
        item.pop("image", None)
        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item

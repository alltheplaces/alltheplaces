from typing import Any, Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.spiders.subway import SubwaySpider
from locations.structured_data_spider import StructuredDataSpider


class SubwayFRSpider(SitemapSpider, StructuredDataSpider):
    name = "subway_fr"
    item_attributes = SubwaySpider.item_attributes
    allowed_domains = ["restaurants.subwayfrance.fr"]
    sitemap_urls = ["https://restaurants.subwayfrance.fr/fr/sitemap.xml"]
    sitemap_rules = [(r"/subway(?:-[^/]+)?-\d+$", "parse_sd")]
    wanted_types = ["Restaurant"]
    drop_attributes = {"image"}

    def post_process_item(
        self, item: Feature, response: TextResponse, ld_data: dict, **kwargs: Any
    ) -> Iterable[Feature]:
        item["ref"] = item["ref"].rsplit("#store-", 1)[-1]
        apply_category(Categories.FAST_FOOD, item)
        item["extras"]["cuisine"] = "sandwich"
        item["extras"]["takeaway"] = "yes"
        yield item

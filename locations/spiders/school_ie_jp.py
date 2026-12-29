from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class SchoolIEJPSpider(SitemapSpider, StructuredDataSpider):
    name = "school_ie_jp"
    item_attributes = {"brand": "スクールIE", "brand_wikidata": "Q126708598"}
    allowed_domains = ["www.schoolie-net.jp"]
    sitemap_urls = ["https://www.schoolie-net.jp/sitemap.xml"]
    sitemap_rules = [(r"/classrooms/detail/(\d+)/$", "parse_sd")]
    wanted_types = ["LocalBusiness"]
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("スクールIE")
        apply_category(Categories.PREP_SCHOOL, item)
        yield item

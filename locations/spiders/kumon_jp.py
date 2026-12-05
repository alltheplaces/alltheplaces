from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class KumonJPSpider(SitemapSpider, StructuredDataSpider):
    name = "kumon_jp"
    item_attributes = {"brand": "KUMON", "brand_wikidata": "Q142054"}
    sitemap_urls = ["https://www.kumon.ne.jp/sitemap.xml"]
    sitemap_rules = [(r"/enter/search/classroom/\d+/index\.html$", "parse_sd")]
    wanted_types = ["EducationalOrganization"]
    search_for_amenity_features = False
    # Every page carries the brand-wide logo and social accounts
    drop_attributes = {"image", "twitter", "facebook"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("公文式 ")
        item["lat"], item["lon"] = response.xpath('//a[@id="classroom_gmap"]/@href').get().split("q=")[1].split(",")
        apply_category(Categories.PREP_SCHOOL, item)
        yield item

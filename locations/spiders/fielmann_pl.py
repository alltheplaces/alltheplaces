from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class FielmannPLSpider(SitemapSpider, StructuredDataSpider):
    name = "fielmann_pl"
    item_attributes = {"brand": "Fielmann", "brand_wikidata": "Q457822"}
    sitemap_urls = ["https://www.fielmann.pl/pl-pl/stores-details01.xml"]
    search_for_facebook = False

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item.pop("name", None)
        item["ref"] = item["ref"].split("/")[-2]
        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item

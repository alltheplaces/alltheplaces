from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class BlomsterlandetSESpider(SitemapSpider, StructuredDataSpider):
    name = "blomsterlandet_se"
    item_attributes = {"brand": "Blomsterlandet", "brand_wikidata": "Q10431512"}
    sitemap_urls = ["https://www.blomsterlandet.se/robots.txt"]
    sitemap_rules = [(r"/hitta-din-butik/[^/]+$", "parse_sd")]
    wanted_types = ["GardenStore"]
    name_is_branch = True

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if item.get("facebook") == "https://www.facebook.com/Blomsterlandet/":
            item["facebook"] = None  # The brand's page, not the shop's
        apply_category(Categories.SHOP_GARDEN_CENTRE, item)
        yield item

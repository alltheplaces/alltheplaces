from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ToolstationBENLSpider(SitemapSpider, StructuredDataSpider):
    name = "toolstation_be_nl"
    item_attributes = {"brand": "Toolstation", "brand_wikidata": "Q7824103"}
    sitemap_urls = ["https://www.toolstation.nl/sitemap/branches.xml"]
    sitemap_rules = [(r"/branches/[^/]+$", "parse_sd")]
    wanted_types = ["LocalBusiness"]
    drop_attributes = {"email", "facebook", "image", "phone"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = item["website"] = response.url
        item["branch"] = item.pop("name")
        item["street_address"] = item.pop("city")  # The street is in addressLocality
        apply_category(Categories.SHOP_DOITYOURSELF, item)
        yield item

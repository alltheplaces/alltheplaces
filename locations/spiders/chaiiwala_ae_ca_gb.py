import re
from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ChaiiwalaAECAGBSpider(SitemapSpider, StructuredDataSpider):
    name = "chaiiwala_ae_ca_gb"
    item_attributes = {"brand": "Chaiiwala", "brand_wikidata": "Q124478909"}
    sitemap_urls = ["https://www.chaiiwala.co.uk/sitemap.xml", "https://chaiiwalaoflondon.ca/sitemap.xml"]
    sitemap_rules = [
        (r"chaiiwala\.co\.uk/locations/[^/]+/[^/]+$", "parse_sd"),
        (r"chaiiwalaoflondon\.ca/locations/[^/]+/$", "parse_sd"),
    ]
    wanted_types = ["CafeOrCoffeeShop"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = re.sub(r"^chaiiwala of london\s*[–-]\s*", "", item.pop("name"), flags=re.IGNORECASE)
        apply_category(Categories.CAFE, item)
        yield item

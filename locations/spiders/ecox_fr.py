from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class EcoxFRSpider(SitemapSpider, StructuredDataSpider):
    name = "ecox_fr"
    item_attributes = {"brand": "Ecox", "brand_wikidata": "Q140391739"}
    sitemap_urls = ["https://www.ecox.fr/sitemap.xml"]
    sitemap_rules = [(r"https://www\.ecox\.fr/magasins/[^/]+$", "parse_sd")]
    wanted_types = ["BicycleStore"]
    drop_attributes = {"image", "facebook", "twitter"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        # A second block for the same shop only has its rating.
        if not ld_data.get("address"):
            return
        item["branch"] = item.pop("name").removeprefix("ECOX ")
        apply_category(Categories.SHOP_BICYCLE, item)
        yield item

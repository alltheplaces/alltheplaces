from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ArmorLuxFRSpider(SitemapSpider, StructuredDataSpider):
    name = "armor_lux_fr"
    item_attributes = {"brand": "Armor Lux", "brand_wikidata": "Q951079"}
    sitemap_urls = ["https://www.armorlux.com/sitemap_metaobject_pages_1.xml"]
    sitemap_rules = [(r"/pages/stores/mag-\d+$", "parse_sd")]
    wanted_types = ["Store"]
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").title()
        item["ref"] = response.url.rsplit("/", 1)[-1]
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item

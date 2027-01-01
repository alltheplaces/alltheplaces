from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Clothes, apply_category, apply_clothes
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class GerardDarelSpider(SitemapSpider, StructuredDataSpider):
    name = "gerard_darel"
    item_attributes = {"name": "Gérard Darel", "brand": "Gérard Darel", "brand_wikidata": "Q3123882"}
    sitemap_urls = ["https://boutiques.gerarddarel.com/sitemap.xml"]
    sitemap_rules = [
        (r"/fr/(?:france|monaco)/.+/gerard-darel", "parse"),
        (r"/en/(?!france/|monaco/).+/gerard-darel", "parse"),
    ]
    wanted_types = ["LocalBusiness"]
    drop_attributes = ["facebook"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = item["ref"].split("/")[-1]
        item["branch"] = item.pop("name").removeprefix("Gerard Darel ")
        apply_category(Categories.SHOP_CLOTHES, item)
        apply_clothes(Clothes.WOMEN, item)

        yield item

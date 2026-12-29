from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class IhHotelsITSpider(SitemapSpider, StructuredDataSpider):
    name = "ih_hotels_it"
    item_attributes = {"brand": "iH Hotel", "brand_wikidata": "Q126033607"}
    sitemap_urls = ["https://ih-hotels.com/page-sitemap.xml"]
    sitemap_rules = [(r"^https://ih-hotels\.com/city-hotel/(?:[^/]+/)?ih-hotels-[^/]+/$", "parse_sd")]
    wanted_types = ["Hotel"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("iH Hotels ")
        if response.xpath('//strong[contains(text(), "iH ApartHotels")]'):
            apply_category(Categories.TOURISM_APARTMENT, item)
        else:
            apply_category(Categories.HOTEL, item)
        yield item

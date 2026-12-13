from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.structured_data_spider import StructuredDataSpider


class CottageInnPizzaUSSpider(SitemapSpider, StructuredDataSpider):
    name = "cottage_inn_pizza_us"
    item_attributes = {"brand": "Cottage Inn Pizza", "brand_wikidata": "Q16988753"}
    sitemap_urls = ["https://locations.cottageinn.com/sitemap.xml"]
    sitemap_rules = [(r"/cottage-inn-pizza(-and-pub)?-[0-9a-f]+$", "parse_sd")]
    wanted_types = ["FastFoodRestaurant"]
    drop_attributes = {"image", "email"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = (
            response.xpath('//*[contains(@class, "Location-Name")]/text()').get("").removeprefix("Cottage Inn Pizza ")
        )
        if not item.get("street_address"):
            item["street_address"] = merge_address_lines(
                [
                    response.xpath('//*[@class="c-address-street-1"]/text()').get(""),
                    response.xpath('//*[@class="c-address-street-2"]/text()').get(""),
                ]
            )
        apply_category(Categories.FAST_FOOD, item)
        yield item

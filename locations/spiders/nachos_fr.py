from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class NachosFRSpider(SitemapSpider, StructuredDataSpider):
    name = "nachos_fr"
    item_attributes = {
        "brand": "Nachos",
        "brand_wikidata": "Q141119389",
    }
    sitemap_urls = ["https://nachos.fr/restaurant-mexicain-sitemap1.xml"]
    wanted_types = ["Restaurant"]
    drop_attributes = {"image", "twitter", "facebook"}

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name").removeprefix("NACHOS ")
        apply_category(Categories.FAST_FOOD, item)
        yield item

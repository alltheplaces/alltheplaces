from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class APlusGlassFRSpider(SitemapSpider, StructuredDataSpider):
    name = "a_plus_glass_fr"
    item_attributes = {"brand": "A+Glass", "brand_wikidata": "Q116688243"}
    drop_attributes = {"facebook"}  # national brand page on every store page
    sitemap_urls = ["https://www.aplusglass.com/service-centers-sitemap.xml"]
    wanted_types = ["AutoRepair"]

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name", "").removeprefix("A+GLASS ")
        apply_category(Categories.SHOP_CAR_REPAIR, item)
        yield item

from scrapy.spiders import SitemapSpider

from locations.items import set_closed
from locations.structured_data_spider import StructuredDataSpider


class TheContainerStoreSpider(SitemapSpider, StructuredDataSpider):
    name = "the_container_store"
    item_attributes = {"brand": "The Container Store", "brand_wikidata": "Q7727445"}
    sitemap_urls = ["https://www.containerstore.com/stores/sitemap1.xml"]
    sitemap_rules = [(r"/stores/", "parse")]
    wanted_types = ["Store"]
    convert_microdata = False
    time_format = "%H:%M:%S"

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name").removeprefix("The Container Store ")
        if item["branch"].endswith(" - Closed"):
            item["branch"] = item["branch"].removesuffix(" - Closed")
            set_closed(item)
        if address := item.get("street_address"):
            item["street_address"] = address.replace("&apos;&apos;", ", ")
        yield item

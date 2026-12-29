from scrapy.spiders import SitemapSpider

from locations.items import set_closed
from locations.structured_data_spider import StructuredDataSpider


class AdvanceAutoPartsUSSpider(SitemapSpider, StructuredDataSpider):
    name = "advance_auto_parts_us"
    item_attributes = {"brand": "Advance Auto Parts", "brand_wikidata": "Q4686051"}
    allowed_domains = ["stores.advanceautoparts.com"]
    drop_attributes = {"twitter", "facebook", "image"}
    sitemap_urls = ["https://stores.advanceautoparts.com/robots.txt"]
    sitemap_rules = [(r"^https:\/\/stores\.advanceautoparts\.com\/(?!es\/)[^/]+/[^/]+/[^/]+$", "parse_sd")]

    def post_process_item(self, item, response, ld_data):
        if item["name"].startswith("Advance Auto Parts - CLOSED - "):
            item["name"] = item["name"].replace(" - CLOSED - ", " - ", 1)
            set_closed(item)
        item["branch"] = item.pop("name").removeprefix("Advance Auto Parts - ")
        yield item

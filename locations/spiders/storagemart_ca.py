import re

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class StoragemartCASpider(StructuredDataSpider):
    name = "storagemart_ca"
    item_attributes = {"brand": "StorageMart", "brand_wikidata": "Q16226585"}
    start_urls = ["https://www.storage-mart.com/sitemap/canada"]
    wanted_types = ["SelfStorage"]
    time_format = "%H:%M:%S"
    drop_attributes = {"image", "facebook", "twitter"}

    def parse(self, response, **kwargs):
        for href in response.xpath('//a/@href[starts-with(., "/")]').getall():
            if re.fullmatch(r"/[a-z-]+/[a-z0-9-]+(/[a-z0-9-]+)?", href) and not href.startswith(
                ("/amenities", "/solutions", "/tips", "/about-us", "/self-storage")
            ):
                yield response.follow(href, callback=self.parse_sd)

    def post_process_item(self, item, response, ld_data, **kwargs):
        if not re.fullmatch(r"[A-Z]\d[A-Z] ?\d[A-Z]\d", item.get("postcode") or ""):
            return
        item["ref"] = ld_data["branchCode"]
        item.pop("name")

        apply_category(Categories.SHOP_STORAGE_RENTAL, item)
        yield item

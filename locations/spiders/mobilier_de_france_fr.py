from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class MobilierDeFranceFRSpider(CrawlSpider, StructuredDataSpider):
    name = "mobilier_de_france_fr"
    item_attributes = {"brand": "Mobilier de France", "brand_wikidata": "Q48759410"}
    allowed_domains = ["www.mobilierdefrance.com"]
    start_urls = ["https://www.mobilierdefrance.com/magasin/"]
    time_format = "%H:%M:%S"
    json_parser = "json5"
    rules = [
        Rule(LinkExtractor(allow=r"/magasin/[^/]+/[^/]+/$"), follow=False, callback="parse_sd"),
    ]

    def post_process_item(self, item, response, ld_data):
        apply_category(Categories.SHOP_FURNITURE, item)
        item["ref"] = item["website"] = response.url
        item["branch"] = item.pop("name").removeprefix("Mobilier de France").split(",")[0].strip() or item["city"]
        if not item.get("phone"):
            item.pop("phone", None)
        yield item

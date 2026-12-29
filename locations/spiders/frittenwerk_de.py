from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class FrittenwerkDESpider(CrawlSpider, StructuredDataSpider):
    name = "frittenwerk_de"
    item_attributes = {"brand": "Frittenwerk", "brand_wikidata": "Q121094275"}
    start_urls = ["https://frittenwerk.com/index.php"]
    rules = [
        Rule(
            LinkExtractor(restrict_xpaths='//li[contains(@class, "locchange")]', deny=r"/index\.php$"), callback="parse"
        )
    ]
    convert_microdata = False

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name").replace("Frittenwerk", "").strip()
        apply_category(Categories.FAST_FOOD, item)
        yield item

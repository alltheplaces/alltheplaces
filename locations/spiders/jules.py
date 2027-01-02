import re

from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, Clothes, apply_category, apply_clothes
from locations.structured_data_spider import StructuredDataSpider


class JulesSpider(CrawlSpider, StructuredDataSpider):
    name = "jules"
    item_attributes = {"brand": "Jules", "brand_wikidata": "Q3188386"}
    start_urls = ["https://www.jules.com/fr-fr/recherche-magasins/"]
    rules = [Rule(LinkExtractor(allow="/magasins/"), callback="parse", follow=True)]

    def post_process_item(self, item, response, ld_data, **kwargs):
        store_id = re.search(r"/magasins/(\d+)/", response.url).group(1)
        locale = "fr-be" if item.get("country") == "BE" else "fr-fr"
        url = f"https://www.jules.com/{locale}/magasins/{store_id}/"
        item["ref"] = url
        item["website"] = url
        item["branch"] = item.pop("name").replace("BRICE - ", "").replace("JULES - ", "")
        apply_category(Categories.SHOP_CLOTHES, item)
        apply_clothes([Clothes.MEN], item)
        yield item

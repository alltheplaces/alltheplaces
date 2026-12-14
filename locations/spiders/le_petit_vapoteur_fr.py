import re

from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.structured_data_spider import StructuredDataSpider


class LePetitVapoteurFRSpider(CrawlSpider, StructuredDataSpider, PlaywrightSpider):
    name = "le_petit_vapoteur_fr"
    item_attributes = {"brand": "Le Petit Vapoteur", "brand_wikidata": "Q86665222"}
    allowed_domains = ["www.lepetitvapoteur.com"]
    start_urls = ["https://www.lepetitvapoteur.com/fr/magasins"]
    rules = [Rule(LinkExtractor(allow=r"/fr/content/(\d+)"), callback="parse_sd", follow=True)]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS

    def pre_process_data(self, ld_data, **kwargs):
        if hours := ld_data.get("openingHours"):
            # Source mixes "10:00", French "9H30", and missing-comma "13:0014:00" separators
            ld_data["openingHours"] = [
                re.sub(r"(\d{1,2}:\d{2})(\d{1,2}:\d{2})", r"\1,\2", re.sub(r"(?<=\d)[hH](?=\d)", ":", h)) for h in hours
            ]

    def post_process_item(self, item, response, ld_data, **kwargs):
        apply_category(Categories.SHOP_E_CIGARETTE, item)
        item["website"] = response.url
        if " - " in ld_data.get("name", ""):
            item["branch"] = ld_data["name"].split(" - ")[-1]
        yield item

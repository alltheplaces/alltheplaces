from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class HabibsBRSpider(Spider):
    name = "habibs_br"
    item_attributes = {"brand": "Habib's", "brand_wikidata": "Q2504930"}
    start_urls = ["https://api.habibs.com.br/v1/stores-latlon"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response, **kwargs):
        for location in response.json():
            fields = location.split("|")
            item = Feature()
            item["ref"] = fields[7]
            item["branch"] = fields[0]
            if fields[1] != "0":
                item["lat"] = fields[1]
                item["lon"] = fields[2]
            item["street_address"] = fields[3]
            item["phone"] = fields[4]
            item["postcode"] = fields[5]
            apply_category(Categories.FAST_FOOD, item)
            yield item

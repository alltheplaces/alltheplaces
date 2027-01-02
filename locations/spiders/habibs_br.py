import re

from scrapy import Spider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class HabibsBRSpider(Spider):
    name = "habibs_br"
    item_attributes = {"brand": "Habib's", "brand_wikidata": "Q2504930"}
    start_urls = ["https://api.habibs.com.br/v1/stores-latlon"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}
    requires_proxy = "BR"

    def parse(self, response, **kwargs):
        for location in response.json():
            fields = location.split("|")
            item = Feature()
            item["ref"] = fields[7]
            item["branch"] = re.sub(r" - (STOP LOSS|H[IÍ]BRID[AO])$| HAB$", "", fields[0])
            item["lat"] = fields[1]
            item["lon"] = fields[2]
            item["street_address"] = fields[3]
            if fields[4] != "11999994444":  # Placeholder number
                item["phone"] = fields[4]
            item["postcode"] = fields[5]
            services = fields[8].split(", ")
            apply_yes_no(Extras.DELIVERY, item, "DELIVERY" in services)
            apply_yes_no(Extras.DRIVE_THROUGH, item, "DRIVE-THRU" in services)
            apply_category(Categories.FAST_FOOD, item)
            yield item

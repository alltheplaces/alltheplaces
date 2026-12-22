import re

from locations.categories import Categories, apply_category
from locations.storefinders.storefrontgateway import StorefrontgatewaySpider


class TheFreshGrocerUSSpider(StorefrontgatewaySpider):
    name = "the_fresh_grocer_us"
    item_attributes = {"brand": "The Fresh Grocer", "brand_wikidata": "Q18389721", "name": "The Fresh Grocer"}
    start_urls = ["https://storefrontgateway.brands.wakefern.com/api/stores"]
    custom_settings = {"DEFAULT_REQUEST_HEADERS": {"X-Site-Host": "https://www.thefreshgrocer.com/"}}

    def post_process_item(self, item, response, location):
        if location["type"] != "Regular":
            return
        item["website"] = f"https://www.thefreshgrocer.com/sm/planning/rsid/{item['ref']}"
        split_name = re.split(r"\s+of\s+", item["name"], flags=re.IGNORECASE)
        if len(split_name) == 2:
            item["name"], item["branch"] = split_name
            item["branch"] = item["branch"].removesuffix(" - Now Open!")
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

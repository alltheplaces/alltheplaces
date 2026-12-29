from locations.categories import Categories, apply_category
from locations.storefinders.storefrontgateway import StorefrontgatewaySpider


class SmartAndFinalUSSpider(StorefrontgatewaySpider):
    name = "smart_and_final_us"
    item_attributes = {"name": "Smart & Final", "brand": "Smart & Final", "brand_wikidata": "Q7543916"}
    start_urls = ["https://storefrontgateway.smartandfinal.com/api/stores"]

    def post_process_item(self, item, response, location):
        item["branch"] = item.pop("name").removeprefix(f"{location['retailerStoreId']} - ")
        item["website"] = f"https://www.smartandfinal.com/sm/planning/rsid/{item['ref']}"
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

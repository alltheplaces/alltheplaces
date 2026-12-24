from chompjs import parse_js_object
from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.items import Feature


class GailsBakeryGBSpider(Spider):
    name = "gails_bakery_gb"
    item_attributes = {"name": "GAIL's Bakery", "brand": "GAIL's Bakery", "brand_wikidata": "Q110662562"}
    start_urls = ["https://gails.com/pages/find-us"]
    drop_attributes = {"image"}

    def parse(self, response):
        scripts = response.xpath("//script").getall()
        for script in scripts:
            if "window.Shopify.stores" in script:
                data = parse_js_object(script)
                break
        for store in data.get("features", []):
            item = Feature()
            item["geometry"] = store["geometry"]
            props = store.get("properties", {})
            item["ref"] = props["storeid"]
            item["street_address"] = props["address1"] + props["address2"]
            item["city"] = props["city"]
            item["image"] = props["image"]
            item["branch"] = props["name"]
            item["postcode"] = props["zip"]

            apply_category(Categories.SHOP_BAKERY, item)
            yield item

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class FiveToGoROSpider(JSONBlobSpider):
    name = "5_to_go_ro"
    item_attributes = {"brand": "5 to go", "brand_wikidata": "Q115684369"}
    start_urls = ["https://fivetogo.ro/wp-json/fivetogo/v1/locations"]

    def post_process_item(self, item: Feature, response, location: dict, **kwargs):
        item["ref"] = str(location["id"])
        item["branch"] = location["n"]
        item["addr_full"] = location["a"]
        item["city"] = location["c"]
        item["state"] = location["j"]
        apply_category(Categories.CAFE, item)
        yield item

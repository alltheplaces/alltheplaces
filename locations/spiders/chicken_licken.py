from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class ChickenLickenSpider(JSONBlobSpider):
    name = "chicken_licken"
    item_attributes = {"brand": "Chicken Licken", "brand_wikidata": "Q4164819"}
    name_is_branch = True
    start_urls = ["https://chickenlicken.co.za/api/stores"]

    def post_process_item(self, item, response, location):
        # The locator includes several northern hemisphere points for southern African stores.
        if float(location["latitude"]) > 0:
            item.pop("lat", None)
            item.pop("lon", None)
        apply_category(Categories.FAST_FOOD, item)
        item["addr_full"] = merge_address_lines([location["address"], location["address2"], location["area"]])
        apply_yes_no(
            Extras.DELIVERY, item, any(location[key] == "1" for key in ("delivery", "delivery_md", "delivery_ue"))
        )
        yield item

import json

import chompjs

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class ChinawokPESpider(JSONBlobSpider):
    name = "chinawok_pe"
    item_attributes = {"brand": "China Wok", "brand_wikidata": "Q5766542"}
    start_urls = ["https://www.chinawok.com.pe/locales"]
    drop_attributes = {"phone"}
    name_is_branch = True

    def extract_json(self, response):
        data_raw = response.xpath(
            '//script[@type="text/x-magento-init"][contains(text(), "storepickupView")]/text()'
        ).get()
        return chompjs.parse_js_object(data_raw)["#storepickup-viewpage"]["Magento_Ui/js/core/app"]["components"][
            "storepickupView"
        ]["config"]["initialStores"]

    def post_process_item(self, item, response, location):
        item["ref"] = location["ngr_source_id"]
        item["branch"] = item["branch"].removeprefix(f"({location['ngr_source_id']})").removeprefix("Tienda").strip()
        item["street_address"] = item.pop("street")
        item["postcode"] = location["postal_code"]
        item["opening_hours"] = OpeningHours()
        for rule in json.loads(location["base_schedule"]):
            for day in rule["days"]:
                item["opening_hours"].add_range(day, rule["time_from"], rule["time_to"])
        apply_category(Categories.FAST_FOOD, item)
        yield item

import json
from typing import Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class BembosPESpider(JSONBlobSpider):
    name = "bembos_pe"
    item_attributes = {"brand": "Bembos", "brand_wikidata": "Q466971"}
    start_urls = ["https://www.bembos.com.pe/locales"]
    drop_attributes = {"phone"}

    def extract_json(self, response):
        data_raw = response.xpath(
            '//script[@type="text/x-magento-init"][contains(text(), "initialStores")]/text()'
        ).get()
        return chompjs.parse_js_object(data_raw)["#storepickup-viewpage"]["Magento_Ui/js/core/app"]["components"][
            "storepickupView"
        ]["config"]["initialStores"]

    def post_process_item(self, item: Feature, response: TextResponse, location: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = location["ngr_source_id"]
        item["branch"] = item.pop("name").split(") ", 1)[1]
        item["street_address"] = item.pop("street")
        item["postcode"] = location["postal_code"]
        item["opening_hours"] = OpeningHours()
        for rule in json.loads(location["base_schedule"]):
            for day in rule["days"]:
                item["opening_hours"].add_range(day, rule["time_from"], rule["time_to"])
        apply_category(Categories.FAST_FOOD, item)
        yield item

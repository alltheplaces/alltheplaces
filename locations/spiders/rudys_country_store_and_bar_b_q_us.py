from typing import Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class RudysCountryStoreAndBarBQUSSpider(JSONBlobSpider):
    name = "rudys_country_store_and_bar_b_q_us"
    item_attributes = {"brand": "Rudy's Country Store and Bar-B-Q", "brand_wikidata": "Q7377556"}
    start_urls = ["https://rudysbbq.com/locations/all"]
    name_is_branch = True
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def extract_json(self, response: TextResponse) -> list:
        return chompjs.parse_js_object(
            response.xpath('//script[contains(text(), "var locationsView = ")]/text()').get()
        )

    def pre_process_data(self, feature: dict) -> None:
        feature["phone"] = feature.pop("Phone1")
        if feature["Address2"]:
            feature["Address"] = merge_address_lines([feature["Address"], feature["Address2"]])

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        oh = OpeningHours()
        oh.add_ranges_from_string(feature["Hours"].replace("Everyday", "Daily"))
        item["opening_hours"] = oh
        apply_category(Categories.RESTAURANT, item)
        yield item

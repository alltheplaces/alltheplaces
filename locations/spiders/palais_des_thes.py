import re
from typing import Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FR, DELIMITERS_FR, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class PalaisDesThesSpider(JSONBlobSpider):
    name = "palais_des_thes"
    item_attributes = {"name": "Palais des Thés", "brand": "Palais des Thés", "brand_wikidata": "Q3225161"}
    start_urls = ["https://www.palaisdesthes.com/fr/boutiques"]
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        script = response.xpath(
            '//script[contains(text(), "Aheadworks_StoreLocator/js/view/location-list") and contains(text(), "locationItems")]/text()'
        ).get()
        return DictParser.get_nested_key(chompjs.parse_js_object(script), "locationItems")

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["location_id"]
        item["branch"] = item["branch"].split("Palais des Thés", 1)[-1].lstrip(" -–—")
        item["street_address"] = item.pop("street")
        item["country"] = feature["country_id"]
        item.pop("state", None)

        hours_text = " ".join(f"{h['day_name']} {h['open_hour']} - {h['close_hour']}" for h in feature["hours"])
        hours_text = re.sub(r"(\d{1,2})h(?!\d)", r"\1:00", hours_text)
        hours_text = re.sub(r"(\d)h", r"\1:", hours_text)
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(hours_text, days=DAYS_FR, delimiters=DELIMITERS_FR)

        apply_category(Categories.SHOP_TEA, item)
        yield item

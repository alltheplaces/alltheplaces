import json
import re

from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.pipelines.address_clean_up import clean_address

DAY_KEYS = {
    "Mo": "monday",
    "Tu": "tuesday",
    "We": "wednesday",
    "Th": "thursday",
    "Fr": "friday",
    "Sa": "sat",
    "Su": "sun",
}


class BiggbyCoffeeUSSpider(Spider):
    name = "biggby_coffee_us"
    item_attributes = {"brand": "Biggby Coffee", "brand_wikidata": "Q4906876"}
    # allowed_domains = ["www.biggby.com"]
    start_urls = ["https://biggby.com/locations/"]

    # def extract_json(self, response):
    #     js_blob = response.xpath('//script[contains(text(), "locations: [{")]/text()').get()
    #     js_blob = "[{" + js_blob.split("locations: [{", 1)[1].split("}]", 1)[0] + "}]"
    #     print(js_blob)
    #     return parse_js_object(js_blob)

    def parse(self, response):
        # print(response.xpath('//*[contains(text(),"feedbackForm")]//text()').get())
        # print(response.text)
        data = json.loads(
            re.search(
                r"locations:\s*(\[.*\])\s*}", response.xpath('//*[contains(text(),"feedbackForm")]//text()').get()
            ).group(1)
        )
        for location in data:
            # print(location,"yyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy")
            location.update(location.pop("meta"))
            item = DictParser.parse(location.get("meta", {}))
            item["ref"] = location.get("store_id")
            item["street_address"] = clean_address([location.get("address_one"), location.get("address_two")])
            if location_map := location.get("location_map"):
                item["addr_full"] = location_map.get("address")
                item["lat"] = location_map.get("lat")
                item["lon"] = location_map.get("lng")
            item["opening_hours"] = self.parse_hours(location)
            apply_category(Categories.CAFE, item)
            yield item

    #     for location in self.extract_json(response):
    #         meta = location.get("meta", {})
    #         if meta.get("store_coming_soon"):
    #             continue
    #         item = DictParser.parse(meta)
    #         item["street_address"] = clean_address([meta.get("address_one"), meta.get("address_two")])
    #         if location_map := meta.get("location_map"):
    #             item["addr_full"] = location_map.get("address")
    #             item["lat"] = location_map.get("lat")
    #             item["lon"] = location_map.get("lng")
    #         item["opening_hours"] = self.parse_hours(meta)
    #         apply_category(Categories.CAFE, item)
    #         apply_yes_no(Extras.WIFI, item, meta.get("wifi"), False)
    #         apply_yes_no(Extras.DRIVE_THROUGH, item, meta.get("drive_thru"), False)
    #         yield item
    #
    def parse_hours(self, meta: dict) -> OpeningHours:
        oh = OpeningHours()
        try:
            for day_abbrev, day_key in DAY_KEYS.items():
                open_hour = meta.get(f"{day_key}_open_hour")
                close_hour = meta.get(f"{day_key}_close_hour")
                if open_hour and close_hour:
                    oh.add_range(day_abbrev, open_hour, close_hour, time_format="%H%M")
        except Exception:
            pass
        return oh

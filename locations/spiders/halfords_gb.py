import json
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.pipelines.address_clean_up import merge_address_lines

HALFORDS_AUTOCENTRE = {"brand": "Halfords Autocentre", "brand_wikidata": "Q5641894"}
NATIONAL_TYRES = {"brand": "National Tyres and Autocare", "brand_wikidata": "Q6979055"}
HALFORDS = {"brand": "Halfords", "brand_wikidata": "Q3398786"}
HALFORDS_GARAGE_SERVICES = {"brand": "Halfords Garage Services", "brand_wikidata": "Q130270919"}


class HalfordsGBSpider(Spider):
    name = "halfords_gb"
    start_urls = ["https://www.halfords.com/locations"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        raw_data = json.loads(response.xpath('//*[@type="application/json"]/text()').get())["__PRELOADED_STATE__"][
            "__reactQuery"
        ]["queries"]
        for location in raw_data:
            data = location.get("state").get("data")

            if not isinstance(data, dict):
                continue

            store_data = data.get("stores")
            if not store_data:
                continue

            for data in store_data:
                if data.get("coordinates").get("latitude") == 0:
                    continue

                item = DictParser.parse(data)
                item["branch"] = item.pop("name")
                item["street_address"] = merge_address_lines([item.pop("street_address"), data.get("address2")])
                item["website"] = "https://www.halfords.com/locations/" + data["storeDetailsLink"]

                item["opening_hours"] = self.parse_hours(data["storeHours"])

                if data["storePrefix"] == "Halfords Autocentre":
                    item.update(HALFORDS_AUTOCENTRE)
                    apply_category(Categories.SHOP_CAR_REPAIR, item)
                elif data["storePrefix"] == "Halfords Garage Services":
                    item.update(HALFORDS_GARAGE_SERVICES)
                    item["name"] = "Halfords Garage Services"
                    apply_category(Categories.SHOP_CAR_REPAIR, item)
                elif data["storePrefix"] == "National Tyres and Autocare":
                    item.update(NATIONAL_TYRES)
                    apply_category(Categories.SHOP_CAR_REPAIR, item)
                elif data["storePrefix"] == "Halfords Store":
                    item.update(HALFORDS)
                    apply_category(Categories.SHOP_CAR_PARTS, item)
                else:
                    item.update(HALFORDS_AUTOCENTRE)
                    apply_category(Categories.SHOP_CAR_REPAIR, item)
                yield item

    @staticmethod
    def parse_hours(store_hours: dict) -> OpeningHours | None:
        # The source gives the hours of the current week, with holiday hours in place of the
        # usual ones. The usual hours are not known in a week with a holiday.
        today = datetime.now(ZoneInfo("Europe/London")).date()
        for holiday in store_hours.get("holidaysRaw") or []:
            holiday_date = date(int(holiday["year"]), int(holiday["month"]), int(holiday["day"]))
            if abs((holiday_date - today).days) < 7:
                return None

        oh = OpeningHours()
        for day_time in store_hours["workingHours"]:
            for day, times in day_time.items():
                for time in times:
                    if time.get("Start") and time.get("Finish"):
                        oh.add_range(day, time["Start"].strip(), time["Finish"].strip())
        return oh

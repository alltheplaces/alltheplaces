import scrapy

from locations.categories import Extras, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS_BG, OpeningHours


class A1BGSpider(scrapy.Spider):
    name = "a1_bg"
    item_attributes = {"brand": "A1", "brand_wikidata": "Q1941592", "country": "BG"}
    requires_proxy = True  # Direct CI requests time out
    allowed_domains = ["www.a1.bg"]
    start_urls = ["https://www.a1.bg/1/mm/shops/mc/index/ma/index/mo/1?ajaxaction=getShopsWithWorkTime"]

    def parse(self, response):
        for store in response.json()["response"]:
            item = DictParser.parse(store)
            item["branch"] = item.pop("name").removeprefix("А1 ").removeprefix("A1 Store ")
            apply_yes_no(Extras.PARKING, item, store["parking"] == "1")
            item["opening_hours"] = self.get_opening_hours(store)
            yield item

    def get_opening_hours(self, store) -> OpeningHours:
        oh = OpeningHours()
        breaks = {entry["bt"]: entry for entry in store.get("breaktime") or []}
        for rule in store["worktime"]:
            days = rule["workday"]
            start, end = rule["hour_from"], rule["hour_to"]
            if pause := breaks.get(days):
                oh.add_ranges_from_string(f"{days} {start}-{pause['bt_from']}", DAYS_BG)
                start = pause["bt_to"]
            oh.add_ranges_from_string(f"{days} {start}-{end}", DAYS_BG)
        return oh

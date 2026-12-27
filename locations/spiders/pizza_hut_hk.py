import scrapy

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS_FULL, OpeningHours


class PizzaHutHKSpider(scrapy.Spider):
    name = "pizza_hut_hk"
    item_attributes = {"brand": "Pizza Hut", "brand_wikidata": "Q191615"}

    start_urls = [
        "https://jrgapp.aigens.com/api/v1/store/store.json?brandId=599961624702976",
    ]

    def parse(self, response, **kwargs):
        for store in response.json()["data"]:
            if store["name"] == str(store["id"]):
                continue
            item = DictParser.parse(store)
            item["addr_full"] = store.get("location").get("line")
            item["opening_hours"] = OpeningHours()
            if openings := store.get("openings"):
                if weekdays := openings.get("weekdays"):
                    for day_time in weekdays:
                        day = day_time.get("weekday")
                        start_time = day_time.get("startTime")
                        close_time = day_time.get("endTime")
                        item["opening_hours"].add_range(day=DAYS_FULL[day], open_time=start_time, close_time=close_time)
            modes = store.get("modes", [])
            apply_yes_no(Extras.TAKEAWAY, item, "takeaway" in modes)
            apply_yes_no(Extras.DELIVERY, item, "delivery" in modes)
            apply_yes_no(Extras.INDOOR_SEATING, item, "dinein" in modes)
            apply_category(Categories.RESTAURANT, item)
            yield item

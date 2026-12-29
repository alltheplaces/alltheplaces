from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class PeppesPizzaNOSpider(Spider):
    name = "peppes_pizza_no"
    item_attributes = {"brand": "Peppes Pizza", "brand_wikidata": "Q911973"}
    start_urls = ["https://api-munu.peppes.no/api/restaurant"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        for location in response.json():
            item = Feature()
            item["ref"] = location["code"]
            item["branch"] = location["name"].removeprefix("Peppes Pizza - ")
            item["street_address"] = location["address"]
            item["city"] = location["postalCodeName"].title()
            item["postcode"] = location["postalCode"]
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            item["opening_hours"] = OpeningHours()
            hours = next(o for o in location["orderTypeInfo"] if o["type"] == "TAKEAWAY")
            for day in hours["openingHoursOfTheWeek"]:
                item["opening_hours"].add_range(
                    sanitise_day(day["day"]), day["openingTime"], day["closingTime"], time_format="%H:%M:%S"
                )
            order_types = {order["type"] for order in location["orderTypeInfo"]}
            apply_yes_no(Extras.TAKEAWAY, item, "TAKEAWAY" in order_types)
            apply_yes_no(Extras.DELIVERY, item, "DELIVERY" in order_types)
            apply_yes_no(Extras.INDOOR_SEATING, item, "DINEIN" in order_types)
            apply_category(Categories.RESTAURANT, item)
            yield item

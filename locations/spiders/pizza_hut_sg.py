import scrapy

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours


class PizzaHutSGSpider(scrapy.Spider):
    name = "pizza_hut_sg"
    item_attributes = {"brand": "Pizza Hut", "brand_wikidata": "Q191615"}
    start_urls = [
        "https://1war1y0px0.execute-api.ap-southeast-1.amazonaws.com/Prod/api/address/GetAvailableStores?latitude=1.385486&longitude=103.845825&radiusKilometers=50"
    ]

    def parse(self, response):
        for poi in response.json()["result"]:
            poi.update(poi.pop("collectionPointGeoLocation"))
            item = DictParser.parse(poi)
            item["branch"] = item.pop("name")
            item["ref"] = poi.get("autoId")
            item["addr_full"] = poi.get("collectionPointAddress1")
            item["postcode"] = poi.get("collectionPointPostalCode")
            if poi.get("openingHour") and poi.get("closingHour") and not poi.get("disabledDaysOfWeek"):
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_days_range(DAYS, poi["openingHour"], poi["closingHour"], "%H:%M:%S")
            apply_category(Categories.RESTAURANT, item)

            yield item

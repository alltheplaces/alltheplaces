from scrapy import Spider

from locations.categories import Categories, Extras, Fuel, apply_category, apply_yes_no
from locations.dict_parser import DictParser


class RoadysUSSpider(Spider):
    name = "roadys_us"
    item_attributes = {"brand": "Roady's", "brand_wikidata": "Q7339701"}
    start_urls = ["https://interstate2.roadys.com/api/public/locations"]

    def parse(self, response):
        for location in response.json()["data"]["locations"]:
            item = DictParser.parse(location)
            item["street_address"] = location.get("locationaddress")
            item["city"] = location.get("locationcity")
            item["state"] = location.get("locationstate")
            item["postcode"] = location.get("locationzip")
            item["lat"] = location.get("locationlat")
            item["lon"] = location.get("locationlong")
            amenities = {entry["name"]: entry["value"] for entry in location["amenities"]}
            apply_yes_no(Extras.ATM, item, amenities.get("ATM(s)") == "1")
            apply_yes_no(Extras.SHOWERS, item, "Showers" in amenities)
            apply_yes_no(Fuel.ADBLUE, item, amenities.get("DEF Available") == "1")
            apply_yes_no(Fuel.DIESEL, item, "Diesel Pumps" in amenities)
            apply_category(Categories.FUEL_STATION, item)

            yield item

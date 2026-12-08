from scrapy import Spider

from locations.categories import Categories, apply_category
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
            apply_category(Categories.FUEL_STATION, item)

            yield item

import json

from scrapy import Selector, Spider

from locations.dict_parser import DictParser
from locations.hours import DAYS_SR, OpeningHours


class AromaRSSpider(Spider):
    name = "aroma_rs"
    item_attributes = {"brand": "Арома", "brand_wikidata": "Q116446961"}
    start_urls = ["https://aromamarketi.rs/lokacije/"]

    def parse(self, response, **kwargs):
        data = response.xpath('//script[@class="module__store_finder__storedata"]/text()').get()

        for location in json.loads(data):
            item = DictParser.parse(location["location"])
            item["country"] = location["location"]["country_short"]
            item["ref"] = item["name"] = location["title"]
            item["opening_hours"] = OpeningHours()
            for row in Selector(text=location["working_hours"]).css("tr"):
                day, hours = row.css("td::text").getall()
                start, end = hours.replace("24h", "24:00").replace("h", "").split(" – ")
                item["opening_hours"].add_range(DAYS_SR[day], start, end, ("%H", "%H:%M"))

            yield item

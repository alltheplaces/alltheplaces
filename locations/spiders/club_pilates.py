import json

from scrapy import Spider

from locations.categories import Categories, Sport, add_sport, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.pipelines.address_clean_up import clean_address

CANADIAN_PROVINCES = {"AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"}


class ClubPilatesSpider(Spider):
    name = "club_pilates"
    item_attributes = {"brand": "Club Pilates", "brand_wikidata": "Q109328844"}
    allowed_domains = ["www.clubpilates.com"]
    start_urls = ["https://www.clubpilates.com/location-search"]

    def parse(self, response):
        data = response.xpath("//textarea[@data-cp-location-search-json]/text()").get()
        for line in data.splitlines():
            if not line.startswith('{"id":'):
                continue
            location = json.loads(line)
            if location["comingSoon"]:
                continue
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            item["street_address"] = clean_address([location["address"], location["address2"]])
            item["country"] = "CA" if location["state"] in CANADIAN_PROVINCES else "US"
            item["website"] = f"https://www.clubpilates.com/location/{location['slug']}"
            if location["photo"]:
                item["image"] = location["photo"]
            item["opening_hours"] = self.parse_hours(location["hours"])
            apply_category(Categories.GYM, item)
            add_sport(Sport.PILATES, item)
            yield item

    def parse_hours(self, hours: str) -> OpeningHours:
        oh = OpeningHours()
        for day, ranges in json.loads(hours).items():
            for open_time, close_time in ranges:
                oh.add_range(sanitise_day(day), open_time, close_time, time_format="%H:%M")
        return oh

from typing import Iterable

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN, OpeningHours, day_range, sanitise_day
from locations.items import Feature


class WhiteSpotCASpider(Spider):
    name = "white_spot_ca"
    item_attributes = {"brand": "White Spot", "brand_wikidata": "Q7995414"}
    start_urls = ["https://www.whitespot.ca/locations"]

    def parse(self, response: TextResponse) -> Iterable[Request]:
        for location in response.css("div.locations__list-item"):
            item = Feature()
            item["ref"] = location.attrib["data-location-id"]
            item["lat"] = location.attrib["data-lat"]
            item["lon"] = location.attrib["data-lng"]
            address = location.css("p.locations__list-item-address::text").get().strip().split(", ")
            item["street_address"] = ", ".join(address[:-2])
            item["city"] = address[-2]
            item["postcode"] = address[-1]
            if phone := location.css("p.locations__list-item-phone a::text").get():
                item["phone"] = phone.strip()
            if location.attrib["data-title"] != item["city"]:
                item["branch"] = location.attrib["data-title"]
            yield response.follow(location.attrib["data-url"], callback=self.parse_store, meta={"item": item})

    def parse_store(self, response: TextResponse) -> Iterable[Feature]:
        item = response.meta["item"]
        item["website"] = response.url
        item["opening_hours"] = self.parse_hours(response)
        apply_category(Categories.RESTAURANT, item)
        yield item

    def parse_hours(self, response: TextResponse) -> OpeningHours:
        oh = OpeningHours()
        for row in response.xpath('//*[contains(@class, "accordion-row__content")]//div[./span]'):
            label, times = (text.strip() for text in row.css("span::text").getall())
            days = label.split(" – ")
            if not (start := sanitise_day(days[0], DAYS_EN)):
                continue
            days = day_range(start, sanitise_day(days[-1], DAYS_EN)) if len(days) > 1 else [start]
            if times == "Closed":
                oh.set_closed(days)
            else:
                open_time, close_time = times.split(" – ")
                for day in days:
                    oh.add_range(day, open_time, close_time, time_format="%I:%M%p")
        return oh

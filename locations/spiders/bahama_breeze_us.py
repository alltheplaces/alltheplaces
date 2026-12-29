from typing import AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature


class BahamaBreezeUSSpider(Spider):
    name = "bahama_breeze_us"
    item_attributes = {"brand": "Bahama Breeze", "brand_wikidata": "Q4842316"}
    allowed_domains = ["bahamabreeze.com"]
    requires_proxy = True

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://www.bahamabreeze.com/locations-sitemap.xml",
            callback=self.parse_sitemap,
        )
        # The Orlando airport unit is missing from the sitemap
        yield JsonRequest(
            url="https://www.bahamabreeze.com/api/restaurants/10065",
            headers={"X-Source-Channel": "WEB"},
            meta={
                "website": "https://www.bahamabreeze.com/locations/fl/orlando/orlando-international-airport-mco/10065"
            },
            callback=self.parse_restaurant,
        )

    def parse_sitemap(self, response: TextResponse) -> Iterable[JsonRequest]:
        for url in response.xpath("//*[local-name()='loc']/text()").getall():
            yield JsonRequest(
                url=f"https://www.bahamabreeze.com/api/restaurants/{url.rstrip('/').split('/')[-1]}",
                headers={"X-Source-Channel": "WEB"},
                meta={"website": url},
                callback=self.parse_restaurant,
            )

    def parse_restaurant(self, response: TextResponse) -> Iterable[Feature]:
        location = response.json()["restaurant"]
        item = DictParser.parse(location["contactDetail"]["address"])
        if location["restaurantNumber"] == 10065:  # this unit's coordinates are published swapped
            item["lat"], item["lon"] = item["lon"], item["lat"]
        item["ref"] = location["restaurantNumber"]
        item["branch"] = location["restaurantName"]
        item["street_address"] = location["contactDetail"]["address"]["street1"]
        item["phone"] = location["contactDetail"]["phoneDetail"][0].get("phoneNumber")
        item["website"] = response.meta["website"]

        item["opening_hours"] = OpeningHours()
        for day in location.get("restaurantHours", []):
            if day.get("isRestaurantClosed"):
                item["opening_hours"].set_closed(day["day"])
                continue
            for hours_info in day.get("hoursInfo", []):
                if hours_info["name"] == "Hours of Operations":
                    item["opening_hours"].add_range(
                        day=day["day"],
                        open_time=hours_info["startTime"],
                        close_time=hours_info["endTime"],
                        time_format="%I:%M %p",
                    )

        apply_category(Categories.RESTAURANT, item)
        yield item

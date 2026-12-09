from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class GinosPizzaAndSpaghettiHouseUSSpider(Spider):
    name = "ginos_pizza_and_spaghetti_house_us"
    item_attributes = {
        "brand": "Gino's Pizza & Spaghetti House",
        "brand_wikidata": "Q5563205",
    }
    start_urls = ["https://ginospizza.com/locations/"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        for store in response.xpath('//div[contains(@class, "card_locations")]'):
            item = Feature()
            item["ref"] = name = store.xpath('.//h2[@class="locations-text"]/text()').get().strip()
            item["lat"], item["lon"] = (
                store.xpath('.//a[starts-with(@href, "geo:")]/@href').get().removeprefix("geo:").split(",")
            )
            lines = store.xpath('.//div[contains(@class, "card__inner_locations")]//p[@class="locations-detail-text"]')
            item["street_address"] = lines[0].xpath("text()").get().strip()
            city, state_postcode = lines[1].xpath("text()").get().strip().split(", ")
            item["city"] = city
            item["state"], item["postcode"] = state_postcode.split(" ")
            item["phone"] = lines[2].xpath("text()").get().strip()
            if name != city:
                item["branch"] = name

            oh = OpeningHours()
            for row in store.xpath('.//div[contains(@class, "card__expander_locations")]//div[@class="row"]'):
                day, hours = row.xpath('.//p[@class="locations-detail-text"]/text()').getall()
                day = sanitise_day(day.strip().removesuffix(":"))
                if hours.strip() == "Closed":
                    oh.set_closed(day)
                else:
                    oh.add_range(day, *hours.strip().split("-"), time_format="%I:%M %p")
            item["opening_hours"] = oh

            apply_category(Categories.FAST_FOOD, item)
            yield item

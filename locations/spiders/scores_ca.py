from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class ScoresCASpider(Spider):
    name = "scores_ca"
    item_attributes = {"brand": "Scores", "brand_wikidata": "Q3476059"}
    allowed_domains = ["www.scores.ca"]
    start_urls = ["https://www.scores.ca/en/restaurants/"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        for store in response.css("article.restaurant-preview"):
            item = Feature()
            item["ref"] = store.attrib["data-id"]
            item["lat"] = store.attrib["data-latitude"]
            item["lon"] = store.attrib["data-longitude"]
            item["branch"] = store.css(".restaurant-preview__title::text").get().removeprefix("Scores Restaurant ")
            address = store.css(".restaurant-preview__address::text").getall()
            item["street_address"] = address[0]
            city, state, postcode = address[1].split(", ")
            item["city"] = city
            item["state"] = state
            item["postcode"] = postcode
            item["website"] = store.css("a.restaurant-preview__link::attr(href)").get()
            yield response.follow(item["website"], self.parse_store, cb_kwargs={"item": item})

    def parse_store(self, response: TextResponse, item: Feature) -> Iterable[Feature]:
        item["phone"] = response.css("a.restaurant-single__detailPhone::attr(aria-label)").get()
        oh = OpeningHours()
        for row in response.css("#restaurant-single-schedules-dining_room tr"):
            day = sanitise_day(row.css("th::text").get())
            hours = row.css("td span::text").get()
            if hours:
                open_time, close_time = hours.split(" - ")
                oh.add_range(day, open_time, close_time, time_format="%H:%M")
            else:
                oh.set_closed(day)
        item["opening_hours"] = oh
        apply_category(Categories.RESTAURANT, item)
        yield item

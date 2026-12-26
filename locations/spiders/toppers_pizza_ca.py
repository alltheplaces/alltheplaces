import re

from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class ToppersPizzaCASpider(Spider):
    name = "toppers_pizza_ca"
    item_attributes = {"brand": "Topper's Pizza", "brand_wikidata": "Q7825105"}
    allowed_domains = ["toppers.ca"]
    start_urls = ["https://orderonline.toppers.ca/"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def parse(self, response):
        pattern = re.compile(
            r"\[\s*(-?\d+\.\d+),\s*(-?\d+\.\d+),\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'[^']*',\s*'<a[^>]*href=\"([^\"]+)\""
        )
        for lat, lon, name, street, city_line, url in pattern.findall(response.text):
            item = Feature()
            item["lat"] = lat
            item["lon"] = lon
            item["street_address"] = street
            item["city"], item["state"], item["postcode"] = re.match(
                r"(.+), ([A-Z]{2}) ([A-Z0-9 ]+)$", city_line
            ).groups()
            item["website"] = url
            item["ref"] = url.split("//", 1)[1].split(".", 1)[0]
            for separator in (" - ", "—"):
                if separator in name:
                    item["branch"] = name.split(separator, 1)[1].strip()
                    break
            yield response.follow(url, callback=self.parse_store, meta={"item": item})

    def parse_store(self, response):
        item = response.meta["item"]
        oh = OpeningHours()
        for row in response.css(".hrs-list li"):
            day = sanitise_day(row.css(".hrs-day::text").get().replace(":", ""))
            hours = row.css(".hrs-time::text").get()
            if day and hours:
                open_time, close_time = hours.split(" - ")
                oh.add_range(day, open_time, close_time, time_format="%I:%M %p")
        item["opening_hours"] = oh
        apply_category(Categories.FAST_FOOD, item)
        yield item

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
    requires_proxy = "CA"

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
            item["branch"] = re.split(" - |—", name, maxsplit=1)[-1]
            yield response.follow(url, callback=self.parse_store, meta={"item": item})

    def parse_store(self, response):
        item = response.meta["item"]
        item["phone"] = response.xpath('//font[starts-with(., "Phone:")]/text()').re_first(r"Phone: (.+)")
        oh = OpeningHours()
        for row in response.css(".hrs-list li"):
            day = sanitise_day(row.css(".hrs-day::text").get().replace(":", ""))
            hours = row.css(".hrs-time::text").get()
            open_time, close_time = hours.split(" - ")
            # Early afternoon closing times are AM/PM typos in the source, so the store's hours can't be trusted
            if re.match(r"(12|01|02):\d\d PM", close_time):
                break
            oh.add_range(day, open_time, close_time, time_format="%I:%M %p")
        else:
            item["opening_hours"] = oh
        apply_category(Categories.FAST_FOOD, item)
        yield item

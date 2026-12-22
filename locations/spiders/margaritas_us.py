import re

from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class MargaritasUSSpider(Spider):
    name = "margaritas_us"
    item_attributes = {"brand": "Margaritas", "brand_wikidata": "Q6760185"}
    start_urls = ["https://margs.com/nearby-margaritas-mexican-restaurant-locations-food-menu/"]

    def parse(self, response):
        for url in response.css('a[href*="/locations/margaritas-"]::attr(href)').getall():
            yield response.follow(url, callback=self.parse_location)

    def parse_location(self, response):
        address_link = response.css("p.address a")
        parts = [p.strip() for p in address_link.xpath("normalize-space(.)").get().split(",") if p.strip()]
        if parts[-1].isdigit():
            state, postcode = parts[-2], parts[-1]
            parts = parts[:-2]
        else:
            state, postcode = parts.pop().rsplit(" ", 1)
        coords = re.search(r"!3d(-?[\d.]+)!4d(-?[\d.]+)", address_link.attrib["href"]) or re.search(
            r"@(-?[\d.]+),(-?[\d.]+)", address_link.attrib["href"]
        )
        item = Feature(
            ref=response.css('link[rel="shortlink"]::attr(href)').get().split("=")[-1],
            street_address=merge_address_lines(parts[:-1]),
            city=parts[-1],
            state=state,
            postcode=postcode,
            lat=coords.group(1),
            lon=coords.group(2),
            phone=response.css("p.phone a").xpath("normalize-space(.)").get(),
            website=response.url,
        )
        oh = OpeningHours()
        for block in response.css("div.hours"):
            days = block.css("div.days strong").xpath("normalize-space(.)").get()
            times = block.css("div.times").xpath("normalize-space(.)").get()
            if (
                not days or not times or "," in days
            ):  # Skip empty blocks, closed notices and date-specific holiday hours
                continue
            start, _, end = [p.strip() for p in days.partition("-")]
            if not (day := sanitise_day(start)):  # Named holidays, e.g. "Christmas Eve"
                continue
            open_time, close_time = times.split(" - ")
            while True:
                oh.add_range(day, open_time, close_time, time_format="%I:%M%p")
                if not end or day == sanitise_day(end):
                    break
                day = DAYS[(DAYS.index(day) + 1) % len(DAYS)]
        item["opening_hours"] = oh
        apply_category(Categories.RESTAURANT, item)
        yield item

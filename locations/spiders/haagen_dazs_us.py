import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class HaagenDazsUSSpider(Spider):
    name = "haagen_dazs_us"
    item_attributes = {"brand": "Häagen-Dazs", "brand_wikidata": "Q1143333"}
    start_urls = ["https://www.icecream.com/us/en/brands/haagen-dazs/shops/find-a-shop"]

    def parse(self, response: TextResponse) -> Iterable:
        yield from response.follow_all(
            response.css('a[href*="/shops/all-shops/"]::attr(href)').getall(), self.parse_shop
        )

    def parse_shop(self, response: TextResponse) -> Iterable[Feature]:
        if not response.css("h1.shop-info__name"):
            return
        item = Feature()
        item["ref"] = response.url.rstrip("/").split("/")[-1]
        item["branch"] = response.css("h1.shop-info__name::text").get()
        item["website"] = response.url
        extract_google_position(item, response)

        lines = [
            line.strip()
            for line in response.xpath('//p[contains(@class, "shop-info__address")]//text()').getall()
            if line.strip()
        ]
        for i, line in enumerate(lines):
            if match := re.match(r"^([A-Z]{2}), (\d{5}(?:-\d{4})?)$", line):
                item["state"] = match.group(1)
                item["postcode"] = match.group(2)
                item["addr_full"] = merge_address_lines(lines[: i + 1])
                if i + 1 < len(lines):
                    item["phone"] = lines[i + 1]
                break

        oh = OpeningHours()
        for row in response.css("li.shop-hours__day-hours"):
            day = sanitise_day(row.css(".shop-hours__day::text").get())
            hours = row.css(".shop-hours__hours::text").get()
            if "Closed" in hours:
                oh.set_closed(day)
            else:
                start, end = hours.split(" - ")
                oh.add_range(day, start, end, time_format="%I:%M %p")
        item["opening_hours"] = oh

        apply_category(Categories.ICE_CREAM, item)
        yield item

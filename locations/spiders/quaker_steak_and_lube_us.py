import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class QuakerSteakAndLubeUSSpider(Spider):
    name = "quaker_steak_and_lube_us"
    item_attributes = {"brand": "Quaker Steak & Lube", "brand_wikidata": "Q7268570"}
    allowed_domains = ["thelube.com"]
    start_urls = ["https://thelube.com/locations/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Any]:
        for url in response.xpath('//a[contains(., "More Info")]/@href').getall():
            yield response.follow(url, callback=self.parse_store)

    def parse_store(self, response: Response) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.url.rstrip("/").split("/")[-1]
        item["website"] = response.url

        heading = "".join(
            response.xpath(
                '//h1[contains(., "Quaker Steak")]//text() | //h2[contains(., "Quaker Steak")]//text()'
            ).getall()
        )
        item["branch"] = heading.replace("Quaker Steak & Lube", "").strip(" ®")

        address = response.xpath(
            '//*[contains(@class, "fa-map-marker-alt")]/ancestor::*[contains(@class, "icon-list-item")]//p//text()'
        ).getall()
        city_line = address.pop().split(", ")
        item["city"] = city_line[0]
        item["state"], item["postcode"] = city_line[1].split(" ")
        item["street_address"] = merge_address_lines(address)

        item["phone"] = response.xpath(
            '//*[contains(@class, "fa-phone")]/ancestor::*[contains(@class, "icon-list-item")]//a/text()'
        ).get()

        if embed := response.xpath('//iframe[contains(@src, "google.com/maps/embed")]/@src').get():
            if coords := re.search(r"!2d(-?\d+\.\d+)!3d(-?\d+\.\d+)", embed):
                item["lon"], item["lat"] = coords.groups()

        oh = OpeningHours()
        for line in response.css("div.store-hours::text").getall():
            line = " ".join(line.split())
            if not line:
                continue
            day, _, hours = line.partition(": ")
            if hours.lower() == "closed":
                oh.set_closed(sanitise_day(day))
            else:
                open_time, close_time = hours.split(" – ")
                oh.add_range(sanitise_day(day), open_time, close_time, time_format="%I:%M %p")
        item["opening_hours"] = oh

        apply_category(Categories.RESTAURANT, item)
        yield item

from typing import Any, Iterable
from urllib.parse import parse_qs, urlparse

from scrapy import Spider
from scrapy.http import Request, Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class ShellLakeStateBankUSSpider(Spider):
    name = "shell_lake_state_bank_us"
    item_attributes = {"brand": "Shell Lake State Bank", "name": "Shell Lake State Bank", "country": "US"}
    start_urls = ["https://shelllakestatebank.com/about-us/locations-atms.html"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request | Feature]:
        for location in response.css("li.location-card"):
            item = Feature()
            item["lat"] = location.attrib["data-latitude"]
            item["lon"] = location.attrib["data-longitude"]
            item["street_address"] = location.attrib["data-address1"]
            item["city"] = location.attrib["data-city"]
            item["state"] = location.attrib["data-state"]
            item["postcode"] = location.attrib["data-zip"]

            details_url = response.urljoin(location.css("a.seeDetails::attr(href)").get())
            item["ref"] = parse_qs(urlparse(details_url).query)["id"][0]

            if location.css(".hasATM"):
                item["name"] = location.attrib["data-title"]
                item["operator"] = self.item_attributes["brand"]
                apply_category(Categories.ATM, item)
                yield item
            else:
                item["branch"] = location.attrib["data-title"]
                item["phone"] = location.css(".contact .value::text").get()
                apply_category(Categories.BANK, item)
                yield Request(details_url, callback=self.parse_hours, cb_kwargs={"item": item})

    def parse_hours(self, response: Response, item: Feature) -> Iterable[Feature]:
        for key, hours_class in (
            ("opening_hours", ".lobbyHours"),
            ("opening_hours:drive_through", ".driveThroughHours"),
        ):
            hours = OpeningHours()
            for row in response.css(f"{hours_class} > div"):
                hours.add_ranges_from_string(
                    f"{row.css('.key::text').get()} {row.css('.value::text').get()}".replace("Noon", "12 p.m.")
                )
            if key == "opening_hours":
                item["opening_hours"] = hours
            else:
                item["extras"][key] = hours.as_opening_hours()
        yield item

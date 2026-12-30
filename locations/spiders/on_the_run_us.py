import re
from typing import Any

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, Fuel, apply_category, apply_yes_no
from locations.hours import OpeningHours
from locations.items import Feature


class OnTheRunUSSpider(Spider):
    name = "on_the_run_us"
    item_attributes = {"brand": "On the Run", "brand_wikidata": "Q16931259"}
    start_urls = ["https://ontherun.com/store-locator/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in re.finditer(
            r"'store_number':\s*(\d+),\s*'lat':\s*([-\d.]+),\s*'lon':\s*([-\d.]+)", response.text
        ):
            item = Feature()
            item["ref"] = location.group(1)
            item["lat"] = location.group(2)
            item["lon"] = location.group(3)
            yield Request(
                url=response.urljoin(f"store/?storenum={item['ref']}"),
                callback=self.parse_store,
                cb_kwargs={"item": item},
            )

    def parse_store(self, response: Response, item: Feature) -> Any:
        address = response.css("h1::text").getall()
        item["street_address"] = address[0]
        item["city"], item["state"], item["postcode"] = address[1].split(", ")
        item["postcode"] = item["postcode"].zfill(5)
        item["phone"] = response.css(".phone-number::text").get()
        item["website"] = response.url

        hours = {
            row.css(".day-name::text").get(): row.xpath("./div[2]/text()").get()
            for row in response.css(".hours-block .day")
        }
        if set(hours.values()) == {"24 Hours"}:
            item["opening_hours"] = "24/7"
        else:
            item["opening_hours"] = OpeningHours()
            for day, value in hours.items():
                if value == "24 Hours":
                    item["opening_hours"].add_range(day, "00:00", "23:59")
                elif value == "Closed":
                    item["opening_hours"].set_closed(day)
                else:
                    open_time, close_time = value.split(" - ")
                    item["opening_hours"].add_range(day, open_time, close_time, time_format=["%I:%M%p", "%I:%M %p"])

        services = {text.strip() for text in response.css(".service_list .service::text").getall()}
        apply_yes_no(Extras.ATM, item, "Atm" in services)
        apply_yes_no(Extras.CAR_WASH, item, "Car Wash" in services)
        apply_yes_no(Fuel.GASOLINE, item, "Gas" in services)
        apply_yes_no(Fuel.DIESEL, item, "Diesel" in services)
        apply_category(Categories.SHOP_CONVENIENCE, item)
        yield item

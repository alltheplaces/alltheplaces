import re
from typing import Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class SuperiorGrocersUSSpider(Spider):
    name = "superior_grocers_us"
    item_attributes = {"brand": "Superior Grocers", "brand_wikidata": "Q124810975"}
    start_urls = ["https://superiorgrocers.com/locations/"]
    custom_settings = {"CONCURRENT_REQUESTS": 1}

    def parse(self, response: Response) -> Iterable[Request]:
        for store in response.xpath('//div[contains(@class, "locationSide")]'):
            item = Feature()
            item["ref"] = re.search(
                r"store=(\d+)", store.xpath('.//a[contains(@href, "/location/")]/@href').get()
            ).group(1)
            item["website"] = response.urljoin(store.xpath('.//a[contains(@href, "/location/")]/@href').get())
            address = store.xpath('./div/div[@style="margin-bottom:2px;"]/text()').getall()
            item["street_address"] = address[0]
            item["city"], state_postcode = address[1].split(", ")
            item["state"], item["postcode"] = state_postcode.split(" ")
            item["phone"] = store.xpath('.//a[starts-with(@href, "tel:")]/@href').get()
            hours = " ".join(
                " ".join(store.xpath('.//div[starts-with(@id, "hours")]/text()').getall())
                .replace("Store Hours:", "")
                .split()
            )
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *hours.split(" - "), time_format="%I:%M%p")
            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield Request(item["website"], callback=self.parse_store, meta={"item": item})

    def parse_store(self, response: Response) -> Iterable[Feature]:
        item = response.meta["item"]
        item["lat"], item["lon"] = response.xpath('//script[contains(., "var latlon")]/text()').re(
            r"var latlon = \[([-\d.]+),\s*([-\d.]+)\]"
        )
        yield item

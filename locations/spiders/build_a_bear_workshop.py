import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response
from scrapy.selector import Selector

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class BuildABearWorkshopSpider(Spider):
    name = "build_a_bear_workshop"
    item_attributes = {"brand": "Build-A-Bear Workshop", "brand_wikidata": "Q1002992"}
    allowed_domains = ["www.buildabear.com"]
    # The store finder lists every store within the radius of the given point,
    # so one search with a radius wider than the Earth returns them all.
    start_urls = ["https://www.buildabear.com/storefinder?showMap=true&lat=40&long=-40&radius=12500"]
    # Akamai answers 403 to requests from outside the US.
    requires_proxy = True
    # Akamai bans the project user agent even through the proxy, so the
    # proxy is left to choose one.
    custom_settings = {"USER_AGENT": None}

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for store in response.xpath('//div[@class="store-details"]'):
            branch = store.xpath('.//h4[@class="storeName"]/text()').get("").strip()
            if branch.startswith(("CLOSED - ", "OPENING SOON - ")):
                continue

            item = Feature()
            item["ref"] = store.xpath("@data-store-id").get()
            item["branch"] = branch
            item["lat"] = store.xpath("@data-latitude").get()
            item["lon"] = store.xpath("@data-longitude").get()
            item["website"] = response.urljoin(store.xpath('.//a[@class="store-name-link"]/@href').get())

            *street_lines, locality = store.xpath('.//span[@class="address-line"]/text()').getall()
            item["street_address"] = merge_address_lines([" ".join(line.split()) for line in street_lines])
            # The template prints the city, state and postcode on separate lines.
            city, state, postcode = [line.strip() for line in locality.splitlines() if line.strip()]
            item["city"] = city.removesuffix(",")
            item["state"] = None if state == "?" else state
            item["postcode"] = postcode

            if (phone := store.xpath('.//a[@class="storelocator-phone"]/text()').get()) != "null":
                item["phone"] = phone

            item["opening_hours"] = self.parse_hours(store)
            apply_category(Categories.SHOP_TOYS, item)
            yield item

    def parse_hours(self, store: Selector) -> OpeningHours:
        # "Sun, Nov 29th: 10:00AM-6:00PM" for the coming week, or "Sunday: 10:00AM-7:00PM".
        hours_text = " ".join(store.xpath('.//div[contains(@class, "store-availability-info")]//text()').getall())
        oh = OpeningHours()
        for day, hours in re.findall(
            r"\b(Sun|Mon|Tue|Wed|Thu|Fri|Sat)\w*[^:]*:\s*(Closed|[\d:APM]+\s*-\s*[\d:APM]+)", hours_text
        ):
            if hours == "Closed":
                oh.set_closed(sanitise_day(day))
            else:
                open_time, close_time = (time.strip() for time in hours.split("-"))
                oh.add_range(sanitise_day(day), open_time, close_time, "%I:%M%p")
        return oh

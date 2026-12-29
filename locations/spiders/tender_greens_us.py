import re
from typing import Any, Iterable
from urllib.parse import unquote

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.user_agents import BROWSER_DEFAULT

ADDRESS = re.compile(r"(.+), ([A-Z]{2}) (\d{5})")


class TenderGreensUSSpider(Spider):
    name = "tender_greens_us"
    item_attributes = {"brand": "Tender Greens", "brand_wikidata": "Q113585516"}
    start_urls = ["https://www.tendergreens.com/locations"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT, "DOWNLOAD_TIMEOUT": 60}

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Any]:
        for url in sorted(set(response.xpath('//a[contains(@href, "/locations/")]/@href').getall())):
            if url.rstrip("/").rsplit("/", 1)[-1] != "locations":
                yield response.follow(url, callback=self.parse_store)

    def parse_store(self, response: Response) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1]
        item["branch"] = response.xpath('//h2[contains(@class, "elementor-heading-title")]/text()').get()
        item["website"] = response.url
        if phone := response.xpath('//a[contains(@href, "tel:")]/@href').get():
            item["phone"] = unquote(phone)

        for widget in response.xpath('//div[contains(@class, "elementor-widget-text-editor")]'):
            lines = [line.strip() for line in widget.xpath(".//text()").getall() if line.strip()]
            if lines and (match := ADDRESS.fullmatch(lines[-1])):
                item["street_address"] = merge_address_lines(lines[:-1])
                item["city"], item["state"], item["postcode"] = match.groups()
                break

        # Coordinates in the Google Maps link beside the address, in one of
        # "...!3d37.8722444!4d-122.2688664", "?ll=34.060544,-118.444413" or
        # "/place/.../@34.0164994,-118.4985224,15z" form.
        maps = response.xpath('//a[contains(@href, "google.com/maps")]/@href').get("")
        if coordinates := (
            re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", maps)
            or re.search(r"[?&]ll=(-?\d+\.\d+),(-?\d+\.\d+)", maps)
            or re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", maps)
        ):
            item["lat"], item["lon"] = coordinates.groups()

        oh = OpeningHours()
        for row in response.xpath("//table[1]//tr[position()>1]"):
            cells = [cell.strip() for cell in row.xpath(".//text()").getall() if cell.strip()]
            if len(cells) == 2 and (day := sanitise_day(cells[0])):
                if cells[1] == "CLOSED":
                    oh.set_closed(day)
                else:
                    oh.add_range(day, *cells[1].split(" - "), time_format="%I:%M%p")
        item["opening_hours"] = oh

        apply_category(Categories.FAST_FOOD, item)
        yield item

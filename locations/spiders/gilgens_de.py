import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours, day_range, sanitise_day
from locations.items import Feature


class GilgensDESpider(Spider):
    name = "gilgens_de"
    item_attributes = {"brand": "Gilgen's", "brand_wikidata": "Q1524314"}
    allowed_domains = ["www.gilgens.de"]
    start_urls = ["https://www.gilgens.de/Standorte/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for store in response.xpath("//div[contains(@class, 'markermap-markerdata')]"):
            item = Feature()
            item["ref"] = store.xpath("@data-merchant-store-id").get()
            item["lat"], item["lon"] = store.xpath("@data-marker-latlng").get().split(",")
            item["street_address"] = store.xpath("@data-marker-street").get()
            item["phone"] = store.xpath("@data-marker-phone").get()
            item["postcode"], _, item["city"] = store.xpath("@data-marker-city").get().partition(" ")

            branch = store.xpath("@data-merchant-store-label").get()
            if branch != item["city"]:
                item["branch"] = branch

            oh = OpeningHours()
            for line in store.xpath(".//div[contains(@class, 'merchant-store-opening-hours')]//small/text()").getall():
                line = line.strip()
                if not line or line[0].isdigit():
                    continue
                times = re.search(r"(\d{1,2}:\d{2}) - (\d{1,2}:\d{2})", line)
                for group in line.split(":")[0].split(","):
                    group = group.strip()
                    if " - " in group:
                        start, end = group.split(" - ")
                        days = day_range(sanitise_day(start, DAYS_DE), sanitise_day(end, DAYS_DE))
                    else:
                        days = [sanitise_day(group, DAYS_DE)]
                    if times:
                        oh.add_days_range(days, times.group(1), times.group(2))
                    else:
                        oh.set_closed(days)
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_BAKERY, item)

            yield item

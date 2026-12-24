import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_SE, DAYS_SE, NAMED_DAY_RANGES_SE, OpeningHours
from locations.items import Feature


class HolyGreensSESpider(Spider):
    name = "holy_greens_se"
    item_attributes = {"brand": "Holy Greens", "brand_wikidata": "Q124048681"}
    start_urls = ["https://holygreens.se/vara-restauranger/"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        markers = {
            marker.xpath("@data-id").get(): (marker.xpath("@data-lat").get(), marker.xpath("@data-lng").get())
            for marker in response.xpath('//div[@class="marker"]')
        }
        for address in response.xpath("//address"):
            item = Feature()
            item["ref"] = address.xpath("./h4/@id").get()
            item["branch"] = address.xpath("./h4/text()").get().title()
            item["lat"], item["lon"] = markers[item["ref"]]
            lines = [line.strip() for line in address.xpath("./text()").getall() if line.strip()]
            item["street_address"] = lines[0]
            match = re.match(r"(\d{3}\s\d{2})\s(.+)", lines[1])
            item["postcode"], item["city"] = match.groups()
            item["phone"] = address.xpath('.//a[contains(@href, "tel:")]/text()').get()
            item["email"] = address.xpath('.//a[contains(@href, "mailto:")]/text()').get().strip()
            oh = OpeningHours()
            oh.add_ranges_from_string(
                " ".join(address.xpath('.//p[@class="hours"]/text()').getall()).split("Avvikande")[0],
                days=DAYS_SE,
                named_day_ranges=NAMED_DAY_RANGES_SE,
                closed=[*CLOSED_SE, "stängt"],
            )
            item["opening_hours"] = oh
            apply_category(Categories.RESTAURANT, item)
            yield item

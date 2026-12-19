import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.pipelines.extract_gb_postcode import extract_gb_postcode


class BoothsGBSpider(CrawlSpider):
    name = "booths_gb"
    item_attributes = {"brand": "Booths", "brand_wikidata": "Q4943949"}
    allowed_domains = ["www.booths.co.uk"]
    start_urls = ["https://www.booths.co.uk/stores/"]
    rules = [Rule(LinkExtractor(allow=r"/store/"), callback="parse_item")]

    def parse_item(self, response: TextResponse) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.url.rstrip("/").split("/")[-1]
        item["website"] = response.url
        if coords := re.search(r"google\.maps\.LatLng\((-?\d+\.\d+), (-?\d+\.\d+)\)", response.text):
            item["lat"], item["lon"] = coords.groups()

        heading = response.xpath("//h1/text()").get("").strip()
        if ", " in heading:
            item["branch"], item["city"] = heading.rsplit(", ", 1)
        else:
            item["city"] = heading

        lines = [line.strip() for line in response.xpath("//address//text()").getall() if line.strip()]
        item["postcode"] = extract_gb_postcode(" ".join(lines))
        if lines and item["postcode"] in lines[-1]:
            lines[-1] = lines[-1].replace(item["postcode"], "").strip()
            if not lines[-1]:
                lines.pop()
        item["street_address"] = merge_address_lines(lines[:-2] if len(lines) >= 4 else lines[:1])

        item["phone"] = response.xpath('//li[@class="phone"]/text()').get()
        item["email"] = response.xpath('//li[@class="email"]/a/text()').get()

        oh = OpeningHours()
        for row in response.xpath('//h4[text()="Store Opening Times"]/following-sibling::dl[1]/dt'):
            days = row.xpath("./text()").get("").strip()
            times = row.xpath("./following-sibling::dd[1]/text()").get("").replace("*", "").strip()
            if not days or "-" not in times:
                continue
            open_time, close_time = times.split(" - ")
            if " - " in days:
                start, end = days.split(" - ")
                days_range = DAYS_FULL[DAYS_FULL.index(start) : DAYS_FULL.index(end) + 1]
            else:
                days_range = [days]
            for day in days_range:
                oh.add_range(day, open_time, close_time, time_format="%I.%M%p")
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

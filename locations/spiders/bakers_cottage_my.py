import re
from typing import Any

from scrapy.http import Response
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class BakersCottageMYSpider(Spider):
    name = "bakers_cottage_my"
    item_attributes = {"brand": "Baker's Cottage", "brand_wikidata": "Q107801364"}
    allowed_domains = ["thebakerscottage.com"]
    start_urls = ["https://thebakerscottage.com/en/outlets"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.css("div.msrItem"):
            item = Feature()
            item["ref"] = item["branch"] = location.css(".outlettit div::text").get().strip()
            item["website"] = response.url
            item["addr_full"] = merge_address_lines(
                [line.strip() for line in location.css(".outletdesc p").xpath(".//text()").getall() if line.strip()]
            )
            if match := re.search(r"\b(\d{5})\b", item["addr_full"]):
                item["postcode"] = match.group(1)
            item["phone"] = location.xpath(
                './/i[contains(@class, "fa-phone")]/parent::div/following-sibling::div[contains(@class, "loc-txt")]/text()'
            ).get()
            if match := re.search(
                r"waze://\?ll=\s*([\d.]+),([\d.]+)", location.xpath('.//a[contains(@href, "waze")]/@href').get("")
            ):
                item["lat"], item["lon"] = match.groups()
            elif match := re.search(
                r"!2d([\d.]+)!3d([\d.]+)", location.xpath('.//a[contains(@href, "google_map")]/@href').get("")
            ):
                item["lon"], item["lat"] = match.groups()
            hours_text = " ".join(
                location.xpath(
                    './/i[contains(@class, "fa-clock-o")]/parent::div/following-sibling::div[contains(@class, "loc-txt")]/text()'
                ).getall()
            )
            note = location.css(".txt12::text").get("")
            if match := re.search(r"(\d{1,2}\.\d{2}\s*[AP]M)\s*-\s*(\d{1,2}\.\d{2}\s*[AP]M)", hours_text):
                item["opening_hours"] = OpeningHours()
                if "Monday - Saturday" in hours_text:
                    item["opening_hours"].add_days_range(DAYS[:6], *match.groups(), time_format="%I.%M %p")
                elif "Monday - Friday" in note:
                    item["opening_hours"].add_days_range(DAYS_WEEKDAY, *match.groups(), time_format="%I.%M %p")
                else:
                    item["opening_hours"].add_days_range(DAYS, *match.groups(), time_format="%I.%M %p")
            apply_category(Categories.SHOP_BAKERY, item)
            yield item

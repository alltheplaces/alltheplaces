from typing import Iterable

from scrapy import Spider
from scrapy.http import Request, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class BurgerfuelSpider(Spider):
    name = "burgerfuel"
    item_attributes = {"brand": "BurgerFuel", "brand_wikidata": "Q4998537"}
    start_urls = [
        "https://www.burgerfuel.com/nz/locations",
        "https://www.burgerfuel.com/ae/locations",
        "https://www.burgerfuel.com/sa/locations",
    ]

    def parse(self, response: TextResponse, **kwargs) -> Iterable[Feature | Request]:
        if "/nz/" in response.url:
            yield from self.parse_nz_stores(response)
        else:
            for url in response.xpath('//a[contains(@href, "/locations-")]/@href').getall():
                yield response.follow(url, callback=self.parse_store)

    def parse_nz_stores(self, response: TextResponse) -> Iterable[Feature]:
        for store in response.xpath("//div[@data-bf-store]"):
            fields = {
                field: store.xpath(f'.//div[@data-f="{field}"]/text()').get()
                for field in ["slug", "name", "address", "postal", "lat", "lng", "phone"]
            }
            if not fields["slug"]:
                continue
            item = Feature()
            item["ref"] = fields["slug"]
            item["branch"] = fields["name"]
            item["addr_full"] = fields["address"].removesuffix(f" {fields['postal']}").strip()
            item["postcode"] = fields["postal"]
            item["lat"] = fields["lat"]
            item["lon"] = fields["lng"]
            item["phone"] = fields["phone"]
            item["website"] = f"https://www.burgerfuel.com/nz/locations/{fields['slug']}"
            item["country"] = "NZ"
            item["opening_hours"] = self.parse_hours(store.xpath('.//div[@data-f="hours"]//p/text()').getall())
            apply_category(Categories.FAST_FOOD, item)
            yield item

    def parse_store(self, response: TextResponse) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.url.rstrip("/").split("/")[-1]
        name = response.xpath("//h1/text()").get("").strip()
        item["branch"] = name.removeprefix("Burgerfuel ").removeprefix("BurgerFuel ")
        item["addr_full"] = response.xpath('//div[text()="Location"]/following-sibling::div[1]/text()').get()
        item["phone"] = response.xpath('//div[text()="Phone"]/following-sibling::div[1]/text()').get()
        item["website"] = response.url
        item["country"] = response.url.split("/")[3].upper()
        item["opening_hours"] = self.parse_hours(
            response.xpath(
                '//div[text()="Store Hours"]/following::div[contains(@class, "w-richtext")][1]//p/text()'
            ).getall()
        )
        apply_category(Categories.FAST_FOOD, item)
        yield item

    @staticmethod
    def parse_hours(ranges: list[str]) -> OpeningHours:
        oh = OpeningHours()
        for range in ranges:
            oh.add_ranges_from_string(range)
        return oh

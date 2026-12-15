import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class JuanPolloUSSpider(Spider):
    name = "juan_pollo_us"
    item_attributes = {"brand": "Juan Pollo", "brand_wikidata": "Q6300799"}
    start_urls = ["https://juanpollo.com/locations/"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for card in response.xpath('//div[contains(concat(" ", normalize-space(@class), " "), " dsm_card ")]'):
            title = card.xpath('.//h4[contains(@class, "dsm_card_title")]/text()').get("").strip()
            if "Coming Soon" in title:
                continue
            description = card.xpath('.//div[contains(@class, "dsm_card_description")]')
            phone = description.xpath('.//a[starts-with(@href, "tel:")]/@href').get("").removeprefix("tel:")
            address = " ".join(
                text.strip()
                for text in description.xpath(".//text()").getall()
                if text.strip()
                and text.strip() not in ("Phone:", "Directions", "|")
                and not text.strip().startswith("(")
            )
            directions = description.xpath('.//a[contains(@href, "google.com/maps/dir")]/@href').get("")
            coords = re.search(r"!1d(-?\d+\.\d+)!2d(-?\d+\.\d+)", directions)
            store_url = card.xpath(
                'ancestor::div[contains(@class, "et_pb_column")][1]//a[starts-with(@href, "https://juanpollo.com/locations/")]/@href'
            ).get()
            item = Feature()
            item["branch"] = title
            item["phone"] = phone
            item["addr_full"] = address
            if coords:
                item["lon"], item["lat"] = coords.groups()
            item["website"] = store_url
            item["ref"] = store_url.rstrip("/").split("/")[-1]
            yield response.follow(store_url, callback=self.parse_store, meta={"item": item})

    def parse_store(self, response: Response) -> Iterable[Feature]:
        item = response.meta["item"]
        text = " ".join(response.xpath("//body//text()").getall())
        oh = OpeningHours()
        for day, opens, closes in re.findall(
            r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(\d{1,2}:\d{2}\s*[AP]M)\s+-\s+(\d{1,2}:\d{2}\s*[AP]M)",
            text,
        ):
            oh.add_range(sanitise_day(day), opens, closes, time_format="%I:%M %p")
        item["opening_hours"] = oh
        apply_category(Categories.FAST_FOOD, item)
        yield item

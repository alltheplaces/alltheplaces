import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_LV, OpeningHours
from locations.items import Feature


class ElviLVSpider(Spider):
    name = "elvi_lv"
    item_attributes = {"brand": "Elvi", "brand_wikidata": "Q20560513"}
    start_urls = ["https://elvi.lv/veikali/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Any]:
        for link in response.css("li.elvi-content-card h2 a::attr(href)").getall():
            yield response.follow(link, callback=self.parse_store)
        for link in response.css("a[href*='/veikali/page/']::attr(href)").getall():
            yield response.follow(link, callback=self.parse)

    def parse_store(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = re.search(r"postid-(\d+)", response.css("body::attr(class)").get()).group(1)
        item["lat"] = float(re.search(r"var lat = ([\d.]+);", response.text).group(1))
        item["lon"] = float(re.search(r"var lng = ([\d.]+);", response.text).group(1))
        item["website"] = response.url

        fields = {}
        for li in response.css(".shop-info .info li"):
            label = li.css("p:first-child::text").get()
            if label:
                fields[label.strip()] = " ".join(" ".join(li.css("p:last-child ::text").getall()).split())

        if address := fields.get("Adrese"):
            item["addr_full"] = address
            if postcode := re.search(r"LV[-\s]*(\d{4})", address):
                item["postcode"] = f"LV-{postcode.group(1)}"
        if phone := fields.get("Tālruņa numurs"):
            item["phone"] = phone.replace(",", ";")
        item["email"] = fields.get("E-pasts")

        if hours := fields.get("Darba laiks"):
            if "Maijs" not in hours and "Sept" not in hours:  # one store publishes seasonal hours only
                hours = re.sub(r"(\w)\.\s*-\s*", r"\1-", hours)
                hours = re.sub(r"\b(Pk|Se|Sv|P|O|T|C|S)\.?, (Pk|Se|Sv|P|O|T|C|S)\b", r"\1-\2", hours)
                if not re.search(r"P|Pk|Se|Sv", hours):
                    hours = "P-Sv " + hours
                hours = re.sub(r"(\d{1,2}[.:]\d{2})\s*-\s*(\d{1,2})\s*$", r"\1-\2:00", hours)
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string(hours, days=DAYS_LV)

        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

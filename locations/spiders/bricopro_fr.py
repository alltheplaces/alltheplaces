import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class BricoproFRSpider(Spider):
    name = "bricopro_fr"
    item_attributes = {"brand": "Bricopro", "brand_wikidata": "Q110069152"}
    start_urls = ["https://www.bricopro.fr/carte-magasins"]

    def parse(self, response: Response) -> Iterable[Response]:
        for href in response.css('a[href^="/carte-magasins/bricopro-"]::attr(href)').getall():
            yield response.follow(href, callback=self.parse_store)

    def parse_store(self, response: Response) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.css("div.store::attr(id)").get()
        item["website"] = response.url
        item["branch"] = response.css("h1.store-header__title::text").get().removeprefix("BRICOPRO ")
        item["operator"] = re.sub(r"\s*\([^)]*\)", "", response.css("span.organization::text").get()).strip()
        item["facebook"] = response.css("a.facebook::attr(href)").get()
        item["street_address"] = merge_address_lines(
            response.css(".store-header__address-street span[class*='address-line']::text").getall()
        )
        item["postcode"] = response.css("span.postal-code::text").get()
        item["city"] = response.css("span.locality::text").get()
        item["phone"] = response.css("a.phone::attr(data-hidden)").get()
        item["email"] = response.css("a.mail::attr(data-hidden)").get()

        directions = response.css('a[href*="maps/dir"]::attr(href)').get()
        if match := re.search(r"origin=(-?[\d.]+),(-?[\d.]+)", directions):
            lat, lon = float(match.group(1)), float(match.group(2))
            if (lat, lon) != (1.0, 1.0):
                item["lat"] = lat
                item["lon"] = lon

        oh = OpeningHours()
        for line in response.css("li.store-header__timetable-line::text").getall():
            day, _, ranges = line.partition(":")
            for hour_range in ranges.split(","):
                if match := re.fullmatch(r"\s*(\d{1,2})h(\d{2})?\s*-\s*(\d{1,2})h(\d{2})?\s*", hour_range):
                    oh.add_range(
                        sanitise_day(day.strip(), DAYS_FR),
                        f"{match.group(1)}:{match.group(2) or '00'}",
                        f"{match.group(3)}:{match.group(4) or '00'}",
                        time_format="%H:%M",
                    )
        for match in re.finditer(
            r"Fermé le (\w+)\.", " ".join(response.css("div.Store-timetable + div ::text").getall())
        ):
            oh.set_closed(sanitise_day(match.group(1), DAYS_FR))
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_DOITYOURSELF, item)
        yield item

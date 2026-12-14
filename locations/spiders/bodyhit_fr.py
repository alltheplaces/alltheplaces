import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature


class BodyhitFRSpider(Spider):
    name = "bodyhit_fr"
    item_attributes = {"brand": "BODYHIT", "brand_wikidata": "Q127575875"}
    start_urls = ["https://bodyhit.fr/les-clubs"]

    postcode_country = {
        "971": "GP",
        "972": "MQ",
        "973": "GF",
        "974": "RE",
        "975": "PM",
        "976": "YT",
        "977": "BL",
        "978": "MF",
        "986": "WF",
        "987": "PF",
        "988": "NC",
        "98": "MC",
    }

    def parse(self, response: Response) -> Iterable[Feature]:
        for div in response.css("div.location-item"):
            item = Feature()
            item["ref"] = div.css('input[id="clubsID"]::attr(value)').get()
            item["branch"] = div.css("div.text.is-tag::text").get().removeprefix("BODYHIT ")
            item["website"] = response.urljoin(div.css("a.horizontal-wrapper::attr(href)").get())
            item["lat"] = float(div.css('input[id="clubsLatitude"]::attr(value)').get())
            item["lon"] = float(div.css('input[id="clubsLongitude"]::attr(value)').get())

            texts = [t.strip() for t in div.css("div.location-detail-div div.text.is-12::text").getall()]
            address = texts[0] if texts else None
            for text in texts[1:]:
                if "@" in text:
                    item["email"] = text
                else:
                    item["phone"] = text

            if address:
                m = re.match(r"^(.*?)[, ]*(\d{5})[, \u200b\u200c]*(.*)$", address)
                if m:
                    item["street_address"] = m.group(1).strip(" ,")
                    item["postcode"] = m.group(2)
                    item["city"] = m.group(3).strip()
                    for prefix, country in self.postcode_country.items():
                        if item["postcode"].startswith(prefix):
                            item["country"] = country
                            break
                else:
                    item["addr_full"] = address

            apply_category(Categories.GYM, item)
            yield response.follow(item["website"], callback=self.parse_club, cb_kwargs={"item": item})

    def parse_club(self, response: Response, item: Feature) -> Iterable[Feature]:
        oh = OpeningHours()
        rows = response.css("div.grid-timing")
        days = rows.css("div.text.is-white:not(.is-right)::text").getall()
        times = rows.css("div.text.is-white.is-right::text").getall()
        for day_name, time_text in zip(days, times):
            day = sanitise_day(day_name.strip(), DAYS_FR)
            if time_text.strip().lower() == "fermé":
                oh.set_closed(day)
                continue
            time_text = re.sub(r"[–—]", "-", time_text)
            time_text = re.sub(r"(\d)\s*h\s*", r"\1:", time_text)
            for session in re.split(r"[/,]", time_text):
                start, end = session.split("-")
                oh.add_range(day, start.strip(), end.strip())
        item["opening_hours"] = oh
        yield item

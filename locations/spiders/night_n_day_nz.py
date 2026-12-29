import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class NightNDayNZSpider(Spider):
    name = "night_n_day_nz"
    item_attributes = {"brand": "Night 'n Day", "brand_wikidata": "Q111955183"}
    start_urls = ["https://www.nightnday.co.nz/stores"]

    def parse(self, response: TextResponse, **kwargs: Any) -> Iterable[Feature]:
        for store in response.css("div.store"):
            link = store.css("h3 a")
            slug = link.attrib["href"].removeprefix("/stores/")
            if slug == "support-centre":  # head office, not a store
                continue
            item = Feature()
            item["ref"] = slug
            item["branch"] = link.css("::text").get().strip().removeprefix("Night 'n Day ")
            item["website"] = response.urljoin(link.attrib["href"])
            item["addr_full"] = store.css('a[href="#map"]::text').get().strip()
            lat, lon = re.search(
                r"centerMap\('([^']+)','([^']+)'\)", store.css('a[href="#map"]').attrib["onclick"]
            ).groups()
            item["lat"] = lat
            item["lon"] = lon
            if phone := store.css('a[href^="tel:"]::text').get():
                item["phone"] = phone
            if email := store.css('a[href^="mailto:"]::text').get():
                item["email"] = email.strip()
            if hours := store.xpath('.//img[contains(@src, "clock")]/parent::div/text()').get():
                hours = hours.strip()
                if hours.lower().startswith("24 hours"):
                    item["opening_hours"] = "24/7"
                elif match := re.fullmatch(
                    r"(\d{1,2}(?::\d{2})?\s*[ap]m)\s*(?:-|to)\s*(\d{1,2}(?::\d{2})?\s*[ap]m),?\s*(7 days)?",
                    hours,
                    re.IGNORECASE,
                ):
                    oh = OpeningHours()
                    oh.add_days_range(
                        DAYS,
                        match.group(1).replace(" ", ""),
                        match.group(2).replace(" ", ""),
                        time_format=["%I:%M%p", "%I%p"],
                    )
                    item["opening_hours"] = oh
            apply_category(Categories.SHOP_CONVENIENCE, item)
            yield item

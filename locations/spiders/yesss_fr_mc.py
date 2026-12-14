import re
from typing import Any, AsyncIterator

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class YesssFrMcSpider(Spider):
    name = "yesss_fr_mc"
    item_attributes = {"brand": "Yesss Électrique", "brand_wikidata": "Q91307483"}

    async def start(self) -> AsyncIterator[Request]:
        yield Request(
            "https://www.yesss-fr.com/agence/recherche/listeagencesdep",
            method="POST",
            body="dep=",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            callback=self.parse_list,
        )

    def parse_list(self, response: Response) -> Any:
        for route in response.css("h3.agencesByDep::attr(data-route)").getall():
            yield Request(
                f"https://www.yesss-fr.com/agence/infos/{route}",
                callback=self.parse_agence,
                cb_kwargs={"route": route},
            )

    def parse_agence(self, response: Response, route: str) -> Any:
        item = Feature()
        item["ref"] = route
        item["branch"] = response.css("#infos_agence h2::text").get()
        item["website"] = f"https://www.yesss-fr.com/infoAgence/{route}"
        item["country"] = "MC" if route == "yesss-monaco" else "FR"

        lat = response.css("#pos_latitude::attr(value)").get()
        if lat != "0.00000000":
            item["lat"] = float(lat)
            item["lon"] = float(response.css("#pos_longitude::attr(value)").get())

        lines = [t.strip() for t in response.css("#infos_agence ul li p::text").getall() if t.strip()]
        postcode_city = re.search(r"(\d{5})\s+([A-Za-zÀ-ÿ].*)$", lines[-1])
        item["postcode"] = postcode_city.group(1)
        item["city"] = postcode_city.group(2)
        item["street_address"] = merge_address_lines(lines[:-1])

        item["phone"] = response.xpath('normalize-space(//li[span[contains(., "Tel")]]/text()[last()])').get()
        item["email"] = response.css('a[href*="contacter-agence-yesss"]::text').get()

        oh = OpeningHours()
        for row in response.css("#infos_agence table tr"):
            day = row.css("th small::text").get()
            times = row.css("td small::text").get()
            if not day or not times:
                continue
            for part in times.split(" et "):
                if part.strip() != "00:00 - 00:00":
                    oh.add_ranges_from_string(f"{day} {part}", DAYS_FR)
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_ELECTRICAL, item)
        yield item

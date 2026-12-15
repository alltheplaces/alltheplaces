import json
import re
from typing import Iterable

import scrapy
from scrapy import Spider
from scrapy.http import Response
from scrapy.selector import Selector

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser


class CamifHabitatFRSpider(Spider):
    name = "camif_habitat_fr"
    item_attributes = {"brand": "Camif Habitat", "brand_wikidata": "Q97366403"}
    start_urls = ["https://www.camif-habitat.fr/implantation-locale/"]

    def parse(self, response: Response) -> Iterable[scrapy.Request]:
        map_config = json.loads(response.xpath('//div[@id="map"]/@data-settings').get())
        for marker in map_config["markers"]:
            popup = Selector(text=marker["popup"])
            yield scrapy.Request(
                popup.xpath('//a[contains(@class, "btn")]/@href').get(),
                callback=self.parse_store,
                cb_kwargs={
                    "lat": float(marker["latitude"]),
                    "lon": float(marker["longitude"]),
                    "branch": popup.xpath('//div[@class="name"]/h3/text()').get().removeprefix("Camif Habitat "),
                },
            )

    def parse_store(self, response: Response, lat: float, lon: float, branch: str) -> Iterable[Feature]:
        item = LinkedDataParser.parse(response, "LocalBusiness")
        item["ref"] = response.url
        item["lat"] = lat
        item["lon"] = lon
        item["branch"] = branch
        item["website"] = response.url
        item.pop("name", None)
        # The visible hours widget is authoritative; JSON-LD merges split sessions (e.g. 08:00-12:00,13:00-19:00) into one range
        oh = OpeningHours()
        for row in response.xpath('//div[contains(@class, "hours__list__item")]'):
            day = row.xpath('.//div[contains(@class, "day")]/text()').get().strip()
            sessions = [
                s.strip() for s in row.xpath('.//div[contains(@class, "opening-hours")]//text()').getall() if s.strip()
            ]
            if sessions == ["Fermé"]:
                oh.set_closed(DAYS_FR[day])
            else:
                times = ",".join(re.sub(r"\s*h\s*", ":", s).replace("–", "-") for s in sessions)
                oh.add_ranges_from_string(f"{day} {times}", days=DAYS_FR)
        item["opening_hours"] = oh
        apply_category(Categories.OFFICE_CONSTRUCTION_COMPANY, item)
        yield item

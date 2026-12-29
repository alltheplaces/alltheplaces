import json
import re
from typing import Any, Iterable

import chompjs
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class RushBowlsUSSpider(Spider):
    name = "rush_bowls_us"
    item_attributes = {"brand": "Rush Bowls", "brand_wikidata": "Q112765292"}
    start_urls = ["https://rushbowls.com/locations"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        match = re.search(r"var locations = ", response.text)
        locations = chompjs.parse_js_object(response.text[match.end() :])
        for location in locations.values():
            if location["status_name"] == "Coming Soon":
                continue

            item = Feature()
            item["ref"] = location["id"]
            if location["name"].strip() not in (
                location["fran_city"].strip(),
                f"{location['fran_city'].strip()}, {location['fran_state_abbrev']}",
            ):
                item["branch"] = location["name"]
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            item["street_address"] = merge_address_lines([location["fran_address"], location["fran_address_2"]])
            item["city"] = location["fran_city"]
            item["state"] = location["fran_state_abbrev"]
            item["postcode"] = location["fran_zip"]
            item["country"] = location["fran_country"]
            item["phone"] = location["fran_phone"]
            item["website"] = response.urljoin(location["fran_web_address"])
            if location["google_place_id"]:
                item["extras"]["ref:google:place_id"] = location["google_place_id"]

            item["opening_hours"] = oh = OpeningHours()
            for period in json.loads(location["gmb_hours"]):
                oh.add_range(
                    period["openDay"].title(),
                    "{:02d}:{:02d}".format(
                        int(period["openTime"].get("hours", 0)), int(period["openTime"].get("minutes", 0))
                    ),
                    "{:02d}:{:02d}".format(
                        int(period["closeTime"].get("hours", 0)), int(period["closeTime"].get("minutes", 0))
                    ),
                )

            apply_category(Categories.FAST_FOOD, item)
            item["extras"]["cuisine"] = "açaí"

            yield item

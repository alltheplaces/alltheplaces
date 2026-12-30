from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class DpdCZSpider(Spider):
    name = "dpd_cz"
    start_urls = ["https://pickup.dpd.cz/api/get-all"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["data"]["items"]:
            is_locker = location["pickup_network_type"] == "dpd_box"
            # Most lockers belong to other networks (AlzaBox, Z-BOX, GLS, One Box, OX Point).
            if is_locker and not location["company"].startswith("DPD"):
                continue
            # Post offices are collected by czech_post_cz.
            if location["company"].startswith("Česká pošta"):
                continue
            item = Feature()
            item["ref"] = location["id"]
            item["lat"], item["lon"] = location["latitude"], location["longitude"]
            item["street"] = location["street"]
            if location["house_number"].strip() not in ("0", "-", "_"):
                item["housenumber"] = location["house_number"]
            item["postcode"] = location["postcode"]
            item["city"] = location["city"]

            item["opening_hours"] = OpeningHours()
            for rule in location["hours"]:
                for period in ("Morning", "Afternoon"):
                    if rule[f"open{period}"]:
                        item["opening_hours"].add_range(
                            DAYS[rule["day"] - 1], rule[f"open{period}"], rule[f"close{period}"]
                        )

            if is_locker:
                item["brand"], item["brand_wikidata"] = "DPD Pickup Box", "Q114273730"
                apply_category(Categories.PARCEL_LOCKER, item)
            else:
                item["name"] = location["company"].removeprefix("DPD Parcel Shop ")
                apply_yes_no(PaymentMethods.CARDS, item, location["cardpayment_allowed"] == 1)
                apply_category(Categories.GENERIC_POI, item)
                item["extras"]["post_office"] = "post_partner"
                item["extras"]["post_office:brand"] = "DPD"
                item["extras"]["post_office:brand:wikidata"] = "Q541030"
            yield item

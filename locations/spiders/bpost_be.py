import json
import re
from typing import Any, Iterable
from urllib.parse import quote

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_FULL, OpeningHours
from locations.items import Feature

BPOST = {"operator": "bpost", "operator_wikidata": "Q740553"}
LANGUAGES = {"D": "nl", "F": "fr", "G": "de"}


class BpostBESpider(Spider):
    name = "bpost_be"
    start_urls = ["https://www.bpost.be/nl/verkooppunten"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable:
        for province in response.xpath('//a[@class="province-list-items"]/@href').getall():
            yield response.follow(province, callback=self.parse_province)

    def parse_province(self, response: Response) -> Iterable[Feature]:
        drupal_settings = json.loads(response.xpath('//script[contains(., "pos_api_response")]/text()').get())
        for location in json.loads(drupal_settings["bpost_poslocator"]["pos_api_response"]):
            props = location["properties"]
            lang = LANGUAGES[props["primary_language"]]
            name = props[f"name_{lang}"].title()
            item = Feature()
            item["ref"] = props["ac_code"]
            item["lat"] = props["latitude"]
            item["lon"] = props["longitude"]
            # Lockers without a street number list "AUTOMAAT" or "DISTRIB" instead
            if props["street_number"] not in ("AUTOMAAT", "DISTRIB"):
                item["housenumber"] = props["street_number"]
            item["street"] = props[f"street_name_{lang}"].title()
            item["postcode"] = props["postal_code_sub_municipality"]
            item["city"] = props[f"sub_municipality_{lang}"].title()
            item["state"] = props[f"province_{lang}"].title()
            # The path the locator shows when a point is selected. Its own slashes ("24/7") stay unencoded, as there.
            item["website"] = "{}/{}/{}-{}/{}".format(
                self.start_urls[0],
                quote(props["province_nl"]),
                quote(props["municipality_nl"]),
                props["postal_code_sub_municipality"],
                quote(props["name_nl"]),
            )

            item["opening_hours"] = OpeningHours()
            for day in DAYS_FULL:
                for slot in (1, 2):
                    if start := props.get(f"{day.lower()}_slot{slot}_start_time"):
                        end = props[f"{day.lower()}_slot{slot}_end_time"]
                        item["opening_hours"].add_range(day, start[11:16], end[11:16])

            type_id = props["type_id"]
            if type_id in (9, 11, 13, 22):
                # Post boxes, lockers and ATMs carry a staff member's, the helpdesk's or the host office's contact instead
                item["phone"] = props.get("phone_number")
                item["email"] = props.get("email")

            if type_id == 11:
                apply_category(Categories.POST_OFFICE, item)
                item.update(BPOST)
                item["branch"] = name
            elif type_id in (9, 22):
                # 9 = shops with a postal counter ("PostPunt"), 22 = parcel-only pick-up points ("PakjesPunt")
                apply_category(Categories.GENERIC_POI, item)
                item["name"] = name
                item["extras"]["post_office"] = "post_partner"
                item["extras"]["post_office:brand"] = "bpost"
                item["extras"]["post_office:brand:wikidata"] = "Q740553"
            elif type_id == 21:
                apply_category(Categories.PARCEL_LOCKER, item)
                item["brand"] = "bpost"
                item["brand_wikidata"] = "Q740553"
                # "PAKJESAUTOMAAT 24/7 STATION LIBRAMONT", "BBOX 24/7 RAVELS WEELDE BPOST"
                item["branch"] = re.sub(
                    r"^(Bbox|Pakjesautomaat|Distributeur De Colis|Paketautomat)( 24/7)?( Bpost)? ", "", name
                )
            elif type_id == 12:
                apply_category(Categories.POST_BOX, item)
                item.update(BPOST)
                # The box number printed on the Redbox, e.g. "RB-6687-021"
                item["ref"] = props["name_en"]
                if pickup := props.get("redbox_pickup_time"):
                    item["extras"]["collection_times"] = "Mo-Fr {:02d}:00".format(int(pickup.removesuffix("h")))
            elif type_id == 13:
                apply_category(Categories.POST_DEPOT, item)
                item.update(BPOST)
                item["name"] = name
            elif type_id == 50:
                # One ATM is listed up to three times under the same ac_code
                apply_category(Categories.ATM, item)
                if '"10016"-"Y"' in props["services"]:
                    item["opening_hours"] = OpeningHours()
                    item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
                elif '"10017"-"Y"' in props["services"]:
                    item["opening_hours"] = OpeningHours()
                    item["opening_hours"].add_days_range(DAYS, "06:00", "23:00")
            else:
                self.logger.error("Unexpected type_id {}".format(type_id))
                continue

            yield item

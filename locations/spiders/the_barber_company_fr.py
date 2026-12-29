import json
import re
from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class TheBarberCompanyFRSpider(Spider):
    name = "the_barber_company_fr"
    item_attributes = {"brand": "The Barber Company"}
    start_urls = ["https://thebarbercompany.fr/trouver-un-salon/france"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        # All salons are embedded (quote-escaped) in a Next.js RSC flight chunk.
        payload = "".join(
            json.loads(chunk)
            for chunk in re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', response.text)
        )
        start = payload.find('"hairdressers":[')
        if start < 0:
            return
        salons = json.JSONDecoder().raw_decode(payload, start + len('"hairdressers":'))[0]

        for salon in salons:
            hairdresser = salon["hairdresser"]
            common = hairdresser["common"]

            item = Feature()
            item["ref"] = hairdresser["code"]
            item["branch"] = common["brand"]
            item["website"] = f"https://thebarbercompany.fr/salons/{hairdresser['slug']}"
            item["phone"] = common["tel"]
            item["email"] = (hairdresser.get("infos") or {}).get("email")

            socials = (hairdresser.get("infos") or {}).get("socials") or {}
            if socials.get("hasFacebookUrl"):
                item["facebook"] = socials.get("facebookUrl")

            picture_and_map = hairdresser.get("pictureAndMap") or {}

            street, _, postcode_city = common["addressLine1"].rpartition(", ")
            item["street_address"] = street
            item["postcode"], _, item["city"] = postcode_city.partition(" ")

            if geo := picture_and_map.get("map"):
                item["lat"] = geo["latitude"]
                item["lon"] = geo["longitude"]

            oh = OpeningHours()
            for day_hours in hairdresser["schedule"]["hours"]:
                day = DAYS[day_hours["dayId"] - 1]
                if not day_hours["isOpen"]:
                    oh.set_closed(day)
                    continue
                opening, closing = day_hours["formattedValue"].split(" ", 1)[1].split(" / ")[0].split(" - ")
                if opening == "null" or closing == "null":
                    oh.set_closed(day)
                    continue
                oh.add_range(day, opening, closing)
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_HAIRDRESSER, item)
            yield item

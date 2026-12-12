import json
import re
from typing import AsyncIterator, Iterable

from scrapy import Request
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines

DAY_MAP = {
    "monday": "Mo",
    "tuesday": "Tu",
    "wednesday": "We",
    "thursday": "Th",
    "friday": "Fr",
    "saturday": "Sa",
    "sunday": "Su",
}
PAGE_DAY_MAP = {
    "Lundi": "Mo",
    "Mardi": "Tu",
    "Mercredi": "We",
    "Jeudi": "Th",
    "Vendredi": "Fr",
    "Samedi": "Sa",
    "Dimanche": "Su",
    # Shopify serves /en-us/ pages with English day names when the request
    # is geolocated outside France (e.g. from CI)
    "Monday": "Mo",
    "Tuesday": "Tu",
    "Wednesday": "We",
    "Thursday": "Th",
    "Friday": "Fr",
    "Saturday": "Sa",
    "Sunday": "Su",
}


class IzacFRLUSpider(JSONBlobSpider):
    name = "izac_fr_lu"
    item_attributes = {"brand": "Izac", "brand_wikidata": "Q127514827"}
    start_urls = ["https://api.ranko.fr/shopify/stores/locator"]
    name_is_branch = True

    async def start(self) -> AsyncIterator[JsonRequest]:
        for url in self.start_urls:
            yield JsonRequest(url, headers={"db": "izac"})

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["is_closed"]:
            return
        item["ref"] = str(feature["id"])
        item["branch"] = feature["name"].removeprefix("IZAC ")
        item["lat"] = feature["latitude"]
        item["lon"] = feature["longitude"]
        item["street_address"] = merge_address_lines([feature["address"], feature["address2"]])
        item["city"] = feature["city"]
        item["postcode"] = feature["zipCode"]
        item["phone"] = feature["phone_number"]
        item["website"] = feature["website"]
        if country := {64: "FR", 113: "LU"}.get(feature["country_id"]):
            item["country"] = country
        item["opening_hours"] = self.api_hours(feature)
        apply_category(Categories.SHOP_CLOTHES, item)
        # Opening hours come from each store's own page (JSON-LD openingHours), not the
        # locator API, which is stale for some stores. Examples: Saint-Denis La Reunion
        # (API monday "14:00-18:30" / sunday "Closed" vs page "Lundi: 9:30 -12:30 /
        # 14:00-18:00" / "Dimanche: 10:00 -19:00") and Arras (API sunday
        # "11:00-13:00|14:00-18:30" vs page "Dimanche : Fermé"). API hours are kept as
        # fallback when a page has no openingHours.
        yield Request(feature["website"], callback=self.parse_store_page, meta={"item": item})

    def api_hours(self, feature: dict) -> OpeningHours:
        oh = OpeningHours()
        for source_day, day in DAY_MAP.items():
            hours = feature[source_day]
            if hours.lower() in ("closed", "fermé"):
                oh.set_closed(day)
                continue
            for segment in hours.split("|"):
                open_time, close_time = segment.split("-")
                oh.add_range(day, open_time, close_time)
        return oh

    def parse_store_page(self, response: TextResponse) -> Iterable[Feature]:
        item = response.meta["item"]
        oh = OpeningHours()
        for script in response.xpath('//script[@type="application/ld+json"]/text()').getall():
            data = json.loads(script)
            for obj in data if isinstance(data, list) else [data]:
                if not isinstance(obj, dict):
                    continue
                for entry in obj.get("openingHours") or []:
                    m = re.match(
                        r"(Lundi|Mardi|Mercredi|Jeudi|Vendredi|Samedi|Dimanche|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s*:?\s*(.*)",
                        entry,
                    )
                    day = PAGE_DAY_MAP[m.group(1)]
                    times = m.group(2).replace("–", "-").replace("—", "-").replace("p.m.", "pm").replace("a.m.", "am")
                    if "fermé" in times.lower() or "closed" in times.lower():
                        oh.set_closed(day)
                        continue
                    for part in re.split(r"[/|;]", times):
                        open_time, close_time = part.replace(" ", "").split("-")
                        oh.add_range(day, open_time, close_time, time_format=["%H:%M", "%I:%M%p"])
        if oh.day_hours or oh.days_closed:
            item["opening_hours"] = oh
        yield item

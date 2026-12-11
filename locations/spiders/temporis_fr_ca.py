import json
import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class TemporisFRCASpider(JSONBlobSpider):
    name = "temporis_fr_ca"
    item_attributes = {"brand": "Temporis", "brand_wikidata": "Q121136602"}
    start_urls = ["https://www.temporis-franchise.fr/agences-interim"]
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        blob = response.xpath('//script[@type="application/json" and @id="agency-directory-data"]/text()').get()
        return json.loads(blob)["mapAgencies"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.OFFICE_EMPLOYMENT_AGENCY, item)
        item["website"] = response.urljoin(feature["url"])
        item["street_address"] = item.pop("addr_full")
        if feature["region"] == "Canada":
            item["country"] = "CA"
            item["state"] = "QC"
        else:
            item["country"] = "FR"

        oh = OpeningHours()
        hours = feature.get("hours") or ""
        if hours and "ferm" not in hours.lower():
            text = re.sub(r"(\d)h(\d)", r"\1:\2", hours)
            text = re.sub(r"\([^)]*\)", "", text)
            parts = []
            for part in text.split("/"):
                ranges = re.findall(r"(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", part)
                if not ranges:
                    continue
                part_l = part.lower()
                if "lundi au jeudi" in part_l:
                    days = ["Mo", "Tu", "We", "Th"]
                elif "lundi au vendredi" in part_l:
                    days = ["Mo", "Tu", "We", "Th", "Fr"]
                elif "mardi au vendredi" in part_l:
                    days = ["Tu", "We", "Th", "Fr"]
                elif "vendredi" in part_l:
                    days = ["Fr"]
                elif "mardi" in part_l:
                    days = ["Tu"]
                else:
                    days = None
                parts.append((days, ranges))
            qualified = {d for days, _ in parts if days for d in days}
            for days, ranges in parts:
                if days is None:
                    days = [d for d in ["Mo", "Tu", "We", "Th", "Fr"] if d not in qualified]
                for start, end in ranges:
                    oh.add_days_range(days, start, end)
            item["opening_hours"] = oh
        yield item

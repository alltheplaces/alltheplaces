import re
from collections import defaultdict
from typing import AsyncIterator, Iterable
from urllib.parse import quote

from scrapy.http import Request, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_ES, DELIMITERS_ES, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.spiders.hyundai_kr import HYUNDAI_SHARED_ATTRIBUTES


class HyundaiCLSpider(JSONBlobSpider):
    name = "hyundai_cl"
    item_attributes = {**HYUNDAI_SHARED_ATTRIBUTES, "name": "Hyundai"}
    locations_key = "data"
    name_is_branch = True
    drop_attributes = {"lat", "lon"}  # Every dealer has the same coordinates in Seattle.
    departments = {
        "ventas": ("phone1", Categories.SHOP_CAR),
        "servicio-tecnico": ("phone2", Categories.SHOP_CAR_REPAIR),
        "repuestos": ("phone3", Categories.SHOP_CAR_PARTS),
    }

    async def start(self) -> AsyncIterator[Request]:
        api = "https://www.hyundai.cl/cms/wp-admin/admin-ajax.php?action="
        regions = await self.crawler.engine.download_async(Request(api + "regions"))
        self.dealer_departments = defaultdict(list)
        for department in self.departments:
            response = await self.crawler.engine.download_async(Request(api + "locals-filter&tipo=" + department))
            for dealer in response.json()["data"]:
                self.dealer_departments[dealer["id"]].append(department)

        for region in regions.json().values():
            url = api + "locals-filter&region=" + quote(region["slug"], safe="")
            yield Request(url, meta={"state": region["name"]})

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if not feature["address"]:
            return
        item["state"] = response.meta["state"]
        departments = self.dealer_departments[feature["id"]]
        if "Servicio y Repuestos" in feature["title"]:
            departments = ["servicio-tecnico", "repuestos"]

        hours, _, service_hours = feature["times"].lower().partition("servicio")
        for department in departments:
            phone, category = self.departments[department]
            listing = item.deepcopy()
            listing["ref"] = f"{item['ref']}-{department}"
            if feature[phone] not in ("", "0"):
                listing["phone"] = feature[phone]
            text = hours
            if service_hours:
                text = {"ventas": hours, "servicio-tecnico": service_hours}.get(department)
            # "Atención Viernes: ..." looks like a temporary or truncated notice, not the weekly hours
            if text and not feature["times"].startswith("Atención Viernes"):
                if "/ vie " in text:
                    text = text.replace("lunes a viernes", "lunes a jueves")
                text = re.sub(r"(?<=\d) (?:y )?(?=\d{1,2}:)", "-", text.replace("–", "-"))
                listing["opening_hours"] = OpeningHours()
                listing["opening_hours"].add_ranges_from_string(text, days=DAYS_ES, delimiters=DELIMITERS_ES)
            if listing["phone"] or text:
                apply_category(category, listing)
                yield listing

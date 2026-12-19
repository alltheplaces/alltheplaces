import re
from typing import AsyncIterator

from scrapy.http import Request

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.json_blob_spider import JSONBlobSpider

API_URL = (
    "https://filialsuche.sparkasse.de/filialfinderapi/?func=get_objects&blz=90090090&latitude=51&longitude=10"
    "&query=blzFilter=ALL%26objectsPerPage=500%26excludeBlz=%26pageNo="
)


class SparkasseDESpider(JSONBlobSpider):
    name = "sparkasse_de"
    item_attributes = {"name": "Sparkasse", "brand": "Sparkasse", "brand_wikidata": "Q13601825"}
    locations_key = "fifiObject"

    async def start(self) -> AsyncIterator[Request]:
        yield Request(API_URL + "1", cb_kwargs={"page": 1})

    def parse(self, response, page):
        if page == 1:
            for next_page in range(2, -(-int(response.json()["numberOfResultObjects"]) // 500) + 1):
                yield Request(API_URL + str(next_page), cb_kwargs={"page": next_page})
        yield from super().parse(response)

    def pre_process_data(self, feature):
        feature["name"] = feature.get("urlTitle")
        feature["street_address"] = feature.pop("street")
        feature["state"] = None
        if "phone" in feature:
            feature["phone"] = f"+49 {feature['phonePreselection']} {feature['phone']}"
        url = feature.pop("url", None)
        if url and not url.startswith(("http://", "https://")):
            url = f"https://{url}" if "." in url and "//" not in url and ":" not in url else None
        feature["website"] = url

    def post_process_item(self, item, response, feature):
        item["branch"] = feature.get("office_name")
        if feature["type"]["groupName"] == "Geldautomat":
            apply_category(Categories.ATM, item)
        else:
            apply_category(Categories.BANK, item)

        item["opening_hours"] = oh = OpeningHours()
        for day, open_time, close_time in re.findall(r"(\d)(\d{4})-\d(\d{4})", feature.get("rawOpeningTimeString", "")):
            oh.add_range(DAYS[int(day) - 1], f"{open_time[:2]}:{open_time[2:]}", f"{close_time[:2]}:{close_time[2:]}")

        images = feature.get("images", {}).get("image", [])
        if isinstance(images, dict):
            images = [images]
        item["image"] = next((i["url"] for i in images if i["imageType"]["id"] == "1"), None)

        yield item

import base64
import json
import re
from typing import AsyncIterator, Iterable

from scrapy.http import Request, Response, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class CentralFoodRetailTHSpider(JSONBlobSpider):
    name = "central_food_retail_th"
    allowed_domains = ["corporate.tops.co.th"]
    brands = {
        "Tops": ("Tops", "Q7825140", Categories.SHOP_SUPERMARKET),
        "Tops Fine Food": ("Tops Fine Food", "Q134932619", Categories.SHOP_SUPERMARKET),
        "Tops Food Hall": ("Tops Food Hall", "Q134932513", Categories.SHOP_SUPERMARKET),
        "Tops Wine Cellar": ("Tops Wine Cellar", "Q134932632", Categories.SHOP_WINE),
    }
    brand_prefix = re.compile(
        r"^(?:tops|ท็อปส์)\s*(?:wine cellar|food hall|fine food|ไวน์ เซลล่?าร์|ฟู้ด(?:ส์)? ฮอลล์|ไฟน์ ฟู้ด)?\s*\|?\s*(?:สาขา)?\s*",
        re.IGNORECASE,
    )

    async def start(self) -> AsyncIterator[Request]:
        yield Request("https://corporate.tops.co.th/th/store/", callback=self.parse_thai)

    def parse_thai(self, response: TextResponse) -> Iterable[Request]:
        self.stores_th = {store["id"]: store for store in self.extract_json(response)}
        yield Request("https://corporate.tops.co.th/store/", callback=self.parse)

    def extract_json(self, response: TextResponse) -> list[dict]:
        return json.loads(base64.b64decode(re.search(r'"branchesPayload":"([^"]+)"', response.text).group(1)))

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["storeType"] == "Tops Daily":
            # A different spider (tops_daily_th) already exists for this brand.
            return
        if feature["storeType"] not in self.brands:
            self.crawler.stats.inc_value(f"atp/{self.name}/unknown_store_type/{feature['storeType']}")
            return

        store_th = self.stores_th.get(feature["id"], {})
        item["ref"] = str(feature["id"])
        item["brand"], item["brand_wikidata"], category = self.brands[feature["storeType"]]
        apply_category(category, item)

        item.pop("name", None)
        item["branch"] = self.brand_prefix.sub("", store_th.get("title") or feature["title"])
        item["extras"]["branch:en"] = self.brand_prefix.sub("", feature["title"])

        item.pop("street_address", None)
        item["addr_full"] = store_th.get("address") or feature["address"]
        item["extras"]["addr_full:en"] = feature["address"]
        item["state"] = store_th.get("province") or feature["province"]
        item["extras"]["state:en"] = feature["province"]

        # There are lots of invalid-looking phone numbers (for example,
        # possibly a phone number followed by local extension code). Ignore
        # such numbers.
        item["phone"] = None
        if phone_number := feature["phone"]:
            if "N/A" not in phone_number:
                phone_number = re.sub(r"[\- ]+", "", phone_number).split(",", 1)[0].split("#", 1)[0]
                if len(phone_number) == 9:
                    item["phone"] = phone_number

        hours_text = feature["hours"].upper()
        # Some hours are copied from Google Maps ("Open · Closes 10 PM").
        if hours_text and "CLOSES" not in hours_text:
            if re.fullmatch(r"24\s*HOURS?", hours_text.strip()):
                hours_text = "00:00-24:00"
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(f"MON-SUN: {hours_text}")

        yield item

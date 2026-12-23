import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours


class TaitoSpider(Spider):
    name = "taito"
    item_attributes = {"brand_wikidata": "Q1054844"}

    start_urls = ["https://www.taito.co.jp/api/LanguageStoreSearch/?isGlobalOnly=false&lang=ja"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for store in response.json():
            store.update(store.pop("StoreData"))
            item = DictParser.parse(store)
            item["ref"] = store.get("StoreID")
            if "http" in store.get("LinkUrl"):
                item["website"] = store.get("LinkUrl")
            else:
                item["website"] = f"https://www.taito.co.jp{store.get('LinkUrl')}"
            item["image"] = "https://" + store.get("ImagePath") + store.get("MobileImageName01")
            item["extras"]["branch:ja-Hira"] = store.get("StoreNameCana")
            item["phone"] = store.get("TelephoneNo")
            if store["FixedHoliday"] == "年中無休":
                if hours := re.fullmatch(r"(\d{1,2}:\d{2})～(\d{1,2}:\d{2})", store["BusinessHours"]):
                    item["opening_hours"] = OpeningHours()
                    item["opening_hours"].add_days_range(DAYS, *hours.groups())
            yield item

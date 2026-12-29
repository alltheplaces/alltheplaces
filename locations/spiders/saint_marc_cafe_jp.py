from typing import AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Extras, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.items import Feature

DELIVERY_PARTNERS = {"UBEReats": ("Uber Eats", "Q21462723"), "Demaecan": ("出前館", "Q11395551")}


class SaintMarcCafeJPSpider(Spider):
    name = "saint_marc_cafe_jp"
    item_attributes = {"brand": "サンマルクカフェ", "brand_wikidata": "Q11305988"}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            "https://www.saint-marc-hd.com/api/shop/search/saintmarccafe/",
            data={"type": "list", "offset": 0, "limit": 1000},
        )

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        for shop in response.json()["result"]["data"]:
            if shop["name"].startswith("【閉店】"):
                continue
            item = DictParser.parse(shop)
            item["lat"] = shop["position"]["lat"]
            item["lon"] = shop["position"]["lng"]
            item["website"] = response.urljoin(shop["url"])
            for prefix in ("サンマルクカフェ＆茶", "サンマルクカフェ＆バー", "サンマルクカフェ"):
                if shop["name"].startswith(prefix):
                    item["branch"] = shop["name"].removeprefix(prefix)
                    break
            if prefix != "サンマルクカフェ":
                # Sub-formats keep their own name, so NSI's name:en/name:ja would be wrong
                item["name"] = item["extras"]["name:ja"] = prefix
                item["extras"]["name:en"] = ""

            open_time, close_time = (t.strip() for t in shop["hours"].split("～"))
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, open_time, close_time)

            partners = [DELIVERY_PARTNERS[d["label"]] for d in shop["delivery"] if d["label"] in DELIVERY_PARTNERS]
            if partners:
                apply_yes_no(Extras.DELIVERY, item, True)
                item["extras"]["delivery:partner"] = ";".join(p[0] for p in partners)
                item["extras"]["delivery:partner:wikidata"] = ";".join(p[1] for p in partners)

            yield item

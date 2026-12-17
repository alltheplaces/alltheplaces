import json
from datetime import datetime
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class HoogvlietNLSpider(JSONBlobSpider):
    name = "hoogvliet_nl"
    item_attributes = {"brand": "Hoogvliet", "brand_wikidata": "Q2770647"}
    start_urls = ["https://hoogvliet.nl/winkels"]

    def extract_json(self, response: Response) -> list[dict]:
        return DictParser.get_nested_key(
            json.loads(response.xpath('//script[@id="__NEXT_DATA__"]/text()').get()), "physicalStores"
        )

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["branchId"]
        item["branch"] = item.pop("name")
        item["website"] = f"https://hoogvliet.nl/winkels/{feature['slug']}"
        apply_category(Categories.SHOP_SUPERMARKET, item)

        oh = OpeningHours()
        seen_days = set()
        for day_hours in feature["openingHours"]:
            day = DAYS[datetime.strptime(day_hours["date"][:10], "%Y-%m-%d").weekday()]
            if day in seen_days:
                continue
            seen_days.add(day)
            if day_hours["closed"]:
                oh.set_closed(day)
            else:
                oh.add_range(day, day_hours["openFrom"], day_hours["openUntil"], time_format="%H:%M:%S")
        if any(oh.day_hours.values()):
            item["opening_hours"] = oh

        yield item

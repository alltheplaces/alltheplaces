from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


def _is_populateable(v: int, payload: list) -> bool:
    return isinstance(v, int) and 0 < v < len(payload)


def populate(index: int, payload: list):
    val = payload[index]
    if isinstance(val, dict):
        for k, v in val.items():
            if _is_populateable(v, payload):
                val[k] = populate(v, payload)
    elif isinstance(val, list):
        for i in range(0, len(val)):
            if _is_populateable(val[i], payload):
                val[i] = populate(val[i], payload)
    return val


class DinoPLSpider(JSONBlobSpider):
    name = "dino_pl"
    item_attributes = {"brand": "Dino", "brand_wikidata": "Q11694239"}
    allowed_domains = ["marketdino.pl"]
    start_urls = ["https://api.marketdino.pl/api/v1/dino_content/filer/regioninfo-geofile/"]
    no_refs = True

    def extract_json(self, response: Response) -> list:
        return [
            v["properties"]
            | {
                "lon": v["geometry"]["coordinates"][0],
                "lat": v["geometry"]["coordinates"][1],
            }
            for v in response.json()["features"]
        ]

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name", "").strip().rsplit(" ", 1)[0]

        apply_category(Categories.SHOP_SUPERMARKET, item)

        try:
            item["opening_hours"] = self.parse_opening_hours(feature)
        except Exception as e:
            self.logger.error(f"Failed to parse opening hours: {e}")

        yield item

    def parse_opening_hours(self, feature: dict) -> OpeningHours:
        oh = OpeningHours()
        for day in DAYS_FULL:
            if times := feature.get("{}Hours".format(day.lower())):
                if times == "nieczynne":
                    oh.set_closed(day)
                else:
                    oh.add_range(day, *times.split("-"))
        return oh

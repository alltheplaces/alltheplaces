import json
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class KathmanduNZSpider(JSONBlobSpider):
    name = "kathmandu_nz"
    item_attributes = {"brand": "Kathmandu", "brand_wikidata": "Q1736294"}
    start_urls = ["https://www.kathmandu.co.nz/pages/stores"]

    def extract_json(self, response: TextResponse) -> list[dict]:
        return json.loads(response.xpath('//script[@id="store-finder-data"]/text()').get())["stores"]

    def pre_process_data(self, feature: dict) -> None:
        feature["street_address"] = feature.pop("address")
        feature["city"] = feature.pop("suburb")
        feature["lat"] = feature.pop("latitude")
        feature["lon"] = feature.pop("longitude")
        feature["website"] = "https://www.kathmandu.co.nz" + feature.pop("url")

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["storeStatus"] != "open":
            return
        item["branch"] = item.pop("name").removeprefix("Kathmandu ")
        item["opening_hours"] = OpeningHours()
        try:
            for day in DAYS_FULL:
                if hours := feature["hours"].get(day.lower()):
                    open_time, close_time = hours.split("-")
                    item["opening_hours"].add_range(day, open_time, close_time)
                else:
                    item["opening_hours"].set_closed(day)
        except (ValueError, AttributeError) as e:
            self.logger.warning(f"Failed to parse opening hours: {e}")
            self.crawler.stats.inc_value("atp/hours/failed")
        apply_category(Categories.SHOP_OUTDOOR, item)
        yield item

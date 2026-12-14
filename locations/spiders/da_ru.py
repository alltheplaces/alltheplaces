import json
from typing import Any

import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class DaRUSpider(scrapy.Spider):
    name = "da_ru"
    item_attributes = {"brand": "ДА!", "brand_wikidata": "Q127829045"}
    start_urls = ["https://market-da.ru/shops/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in json.loads(response.xpath("//@data-map-points").get()):
            item = Feature()
            item["ref"] = location["id"]
            item["lon"], item["lat"] = location["coordinates"]
            card = location["card"]
            # City names are inconsistent, sometimes it's a city name, sometimes it's a district name.
            item["addr_full"] = ", ".join(filter(None, [card.get("city"), card.get("address")]))
            try:
                if hours := card.get("schedule"):
                    item["opening_hours"] = OpeningHours()
                    item["opening_hours"].add_ranges_from_string(f"Mo-Su {hours}")
            except Exception as e:
                self.logger.warning(f"Failed to parse hours': {e}")
                self.crawler.stats.inc_value(f"atp/{self.name}/hours/failed")
            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item

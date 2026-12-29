import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser


class HavannaARSpider(Spider):
    name = "havanna_ar"
    item_attributes = {"brand": "Havanna", "brand_wikidata": "Q2900869"}
    start_urls = ["https://havanna.com.ar/nuestros-locales/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        data = json.loads(re.search(r"var fielMapData = (\{.*?\});", response.text, re.DOTALL).group(1))
        for location in data["locales"]:
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            item["addr_full"] = location["dir"]
            item["city"] = location["barrio_name"]
            try:
                lat, lon = float(location["lat"]), float(location["lng"])
                if not (-56 < lat < -21 and -74 < lon < -53):
                    lat, lon = None, None
            except ValueError:
                lat, lon = None, None
            item["lat"], item["lon"] = lat, lon
            apply_category(Categories.CAFE, item)
            yield item

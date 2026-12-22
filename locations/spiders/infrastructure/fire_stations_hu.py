import json
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser


class FireStationsHUSpider(Spider):
    name = "fire_stations_hu"
    start_urls = ["https://www.katasztrofavedelem.hu/33856/tuzoltosagok-elhelyezkedese"]
    no_refs = True
    station_types = {
        "HTP": ("main_station", "Hivatásos Tűzoltó-parancsnokság"),
        "KvŐ": ("local_station", "Katasztrófavédelmi Őrs"),
        "ÖTP": ("municipal", "Önkormányzati Tűzoltó-parancsnokság"),
        "ÖTE": ("voluntary", None),
    }

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in json.loads(
            response.xpath('//script[contains(text(), "office_Map_data")]/text()').re_first(
                r"office_Map_data = (\[{.+}]);"
            )
        ):
            # KvK, MKI and OKF are disaster management offices, not fire stations
            if location["type"] not in self.station_types:
                continue
            item = DictParser.parse(location)
            station_type, full_name = self.station_types[location["type"]]
            item["extras"]["fire_station:type"] = station_type
            if full_name:
                item["name"] = item["name"].replace(location["type"], full_name)
            apply_category(Categories.FIRE_STATION, item)
            yield item

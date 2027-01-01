import csv
import io
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.licenses import Licenses


class HatsukaichiCityFirefightingWaterSourcesJPSpider(Spider):
    name = "hatsukaichi_city_firefighting_water_sources_jp"
    item_attributes = {"nsi_id": "N/A"}
    dataset_attributes = Licenses.JP_PDLv1.value | {
        "attribution:name:ja": "廿日市市",
        "attribution:name:en": "Hatsukaichi City",
        "attribution:website": "https://hiroshima-opendata.dataeye.jp/datasets/4198",
    }
    allowed_domains = ["hiroshima-opendata.dataeye.jp"]
    start_urls = ["https://hiroshima-opendata.dataeye.jp/resource_download/13048"]
    categories = {
        "消火栓": Categories.FIRE_HYDRANT,
        "私設消火栓": Categories.FIRE_HYDRANT,
        "防火水そう": Categories.EMERGENCY_WATER_TANK,
        "プール": Categories.SUCTION_POINT,
        "井戸": Categories.SUCTION_POINT,
        "河川・溝等": Categories.SUCTION_POINT,
        "海・湖": Categories.SUCTION_POINT,
        "濠・池等": Categories.SUCTION_POINT,
    }

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for row in csv.DictReader(io.StringIO(response.text.lstrip("\ufeff"))):
            # The file ends with empty rows, and two sources have the type "other".
            if not (category := self.categories.get(row["種別"])):
                continue
            item = Feature()
            item["ref"] = row["ID"]
            item["lat"], item["lon"] = row["緯度"], row["経度"]
            item["addr_full"] = row["所在地_連結表記"]
            item["city"] = row["所在地_市区町村"]
            item["state"] = row["所在地_都道府県"]
            if row["種別"] == "消火栓":
                item["operator"], item["operator_wikidata"] = "廿日市市", "Q736897"
            if category == Categories.FIRE_HYDRANT:
                item["extras"]["fire_hydrant:diameter"] = row["口径"].strip()
            apply_category(category, item)
            yield item

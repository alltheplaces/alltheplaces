import csv
import io
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class WakayamaCityWaterTanksJPSpider(Spider):
    name = "wakayama_city_water_tanks_jp"
    item_attributes = {"operator": "和歌山市", "operator_wikidata": "Q200747", "nsi_id": "N/A"}
    dataset_attributes = {
        "license": "Public Data License (Version 1.0)",
        "license:website": "https://www.digital.go.jp/resources/open_data/public_data_license_v1.0",
        "attribution": "required",
        "attribution:name:ja": "和歌山市",
        "attribution:name:en": "Wakayama City",
        "attribution:website": "https://data.bodik.jp/dataset/302015_fire_hydrant",
    }
    allowed_domains = ["data.bodik.jp"]
    start_urls = [
        "https://data.bodik.jp/dataset/74ff83c9-0f34-4501-a262-68da7d512009/resource/7f5820cd-071b-4d1c-8c8c-b6a90e5b5b10/download/302015_fire_hydrant.csv"
    ]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for row in csv.DictReader(io.StringIO(response.text.lstrip("\ufeff"))):
            # The file ends with an empty row.
            if row["種別"] != "防火水槽":
                continue
            item = Feature()
            item["ref"] = row["ID"]
            # Placeholder position outside of the prefecture
            if (row["緯度"], row["経度"]) != ("36.00310858", "135.9971224"):
                item["lat"], item["lon"] = row["緯度"], row["経度"]
            item["addr_full"] = row["所在地_連結表記"]
            item["city"] = row["所在地_市区町村"]
            item["state"] = row["所在地_都道府県"]
            if row["容量_m3"] != "0":
                item["extras"]["water_tank:volume"] = f'{row["容量_m3"]} m3'
            apply_category(Categories.EMERGENCY_WATER_TANK, item)
            yield item

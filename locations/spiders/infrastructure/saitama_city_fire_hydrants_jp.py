import csv
from typing import Any

from pyproj import Transformer
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature

# The source uses the old Tokyo Datum, which is about 450 m off from WGS 84 here.
TOKYO_TO_WGS84 = Transformer.from_pipeline("EPSG:15484")


class SaitamaCityFireHydrantsJPSpider(Spider):
    name = "saitama_city_fire_hydrants_jp"
    item_attributes = {"operator": "さいたま市", "operator_wikidata": "Q134635", "nsi_id": "N/A"}
    dataset_attributes = {
        "license": "Creative Commons Attribution 2.1 Japan",
        "license:website": "https://creativecommons.org/licenses/by/2.1/jp/",
        "license:wikidata": "Q26116436",
        "attribution": "required",
        "attribution:name:ja": "さいたま市",
        "attribution:name:en": "Saitama City",
        "attribution:website": "https://www.city.saitama.lg.jp/006/013/014/002/008/p121267.html",
    }
    allowed_domains = ["www.city.saitama.lg.jp"]
    start_urls = [
        "https://www.city.saitama.lg.jp/006/013/014/002/008/p121267_d/fil/kousetu_syoukasenn.csv",
        "https://www.city.saitama.lg.jp/006/013/014/002/008/p121267_d/fil/kousetu_boukasuisou.csv",
    ]
    no_refs = True
    categories = {
        "公設消火栓": Categories.FIRE_HYDRANT,
        "公設防火水槽": Categories.EMERGENCY_WATER_TANK,
    }

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for row in csv.reader(response.body.decode("cp932").splitlines()):
            # The file starts with a title, a date, the datum and the column names.
            if row[0] not in self.categories or not row[1]:
                continue
            item = Feature()
            item["lat"], item["lon"] = TOKYO_TO_WGS84.transform(float(row[2]), float(row[3]))
            item["city"] = f"さいたま市{row[1]}"
            item["state"] = "埼玉県"
            apply_category(self.categories[row[0]], item)
            yield item

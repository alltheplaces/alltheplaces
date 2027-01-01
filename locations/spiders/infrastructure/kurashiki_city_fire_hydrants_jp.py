import csv
import io
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.licenses import Licenses


class KurashikiCityFireHydrantsJPSpider(Spider):
    name = "kurashiki_city_fire_hydrants_jp"
    item_attributes = {"operator": "倉敷市", "operator_wikidata": "Q467487", "nsi_id": "N/A"}
    dataset_attributes = Licenses.JP_PDLv1.value | {
        "attribution:name:ja": "倉敷市",
        "attribution:name:en": "Kurashiki City",
        "attribution:website": "https://www.okayama-opendata.jp/datasets/1445",
    }
    start_urls = ["https://www.okayama-opendata.jp/ckan_api/package_show?id=1445"]
    categories = {"消火栓": Categories.FIRE_HYDRANT, "防火水そう": Categories.EMERGENCY_WATER_TANK}

    def parse(self, response: Response, **kwargs: Any) -> Any:
        # The newest file is listed first.
        yield response.follow(response.json()["result"]["resources"][0]["url"], self.parse_csv)

    def parse_csv(self, response: Response) -> Any:
        for row in csv.DictReader(io.StringIO(response.text.lstrip("\ufeff"))):
            item = Feature()
            item["ref"] = row["ID"]
            # The file link redirects to a signed URL that expires.
            item["extras"]["@source_uri"] = self.start_urls[0]
            # Two hydrants have a position about 50 km outside of the city.
            if float(row["緯度"]) < 34.9:
                item["lat"], item["lon"] = row["緯度"], row["経度"]
            item["addr_full"] = row["所在地_連結表記"]
            item["city"] = row["所在地_市区町村"]
            item["state"] = row["所在地_都道府県"]
            if row["口径"]:
                item["extras"]["fire_hydrant:diameter"] = row["口径"]
            if "容量:" in row["備考"]:
                item["extras"]["water_tank:volume"] = row["備考"].split("容量:")[1].replace("m3", " m3")
            apply_category(self.categories[row["種別"]], item)
            yield item

import csv
import io
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.licenses import Licenses


class WakayamaCityWifiJPSpider(Spider):
    name = "wakayama_city_wifi_jp"
    item_attributes = {"operator": "和歌山市", "operator_wikidata": "Q200747", "nsi_id": "N/A"}
    dataset_attributes = Licenses.JP_PDLv1.value | {
        "attribution:name:ja": "和歌山市",
        "attribution:name:en": "Wakayama City",
        "attribution:website": "https://data.bodik.jp/dataset/302015_public_wireless_lan",
    }
    allowed_domains = ["data.bodik.jp"]
    start_urls = [
        "https://data.bodik.jp/ja/dataset/c6c6d726-422b-4a3a-b10f-a0fed38f219c/resource/e4bc82e9-13d8-4d2d-a699-08850a325cdf/download/302015_public_wireless_lan.csv"
    ]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for row in csv.DictReader(io.StringIO(response.text.lstrip("\ufeff"))):
            item = Feature()
            item["ref"] = row["ID"]
            item["name"] = row["名称"]
            item["extras"]["name:en"] = row["名称_英語"]
            item["lat"], item["lon"] = row["緯度"], row["経度"]
            item["addr_full"] = row["所在地_連結表記"]
            item["city"] = row["所在地_市区町村"]
            item["state"] = row["所在地_都道府県"]
            item["postcode"] = row["郵便番号"]
            apply_category(Categories.ANTENNA, item)
            item["extras"]["internet_access"] = "wlan"
            item["extras"]["internet_access:ssid"] = row["SSID"]
            yield item

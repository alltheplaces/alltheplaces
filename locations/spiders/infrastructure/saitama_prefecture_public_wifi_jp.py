from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SaitamaPrefecturePublicWifiJPSpider(ArcGISFeatureServerSpider):
    name = "saitama_prefecture_public_wifi_jp"
    item_attributes = {"state": "埼玉県", "nsi_id": "N/A"}
    dataset_attributes = {
        "license": "Public Data License (Version 1.0)",
        "license:website": "https://www.digital.go.jp/resources/open_data/public_data_license_v1.0",
        "attribution": "required",
        "attribution:name:ja": "埼玉県",
        "attribution:name:en": "Saitama Prefecture",
        "attribution:website": "https://opendata.pref.saitama.lg.jp/datasets/674",
    }
    host = "services9.arcgis.com"
    context_path = "n65w8AXGaYPTqFYI/ArcGIS"
    service_id = "公衆無線LANアクセスポイント一覧"
    layer_id = "0"
    # Four access points name a department or a "facility manager" here, so they get no operator.
    operators = {
        "さいたま市": "Q134635",
        "三郷市": "Q853061",
        "上里町": "Q1345287",
        "坂戸市": "Q850344",
        "埼玉県": "Q128186",
        "嵐山町": "Q1358642",
        "戸田市": "Q823874",
        "新座市": "Q386691",
        "日高市": "Q905721",
        "熊谷市": "Q41106",
        "狭山市": "Q824009",
        "飯能市": "Q850472",
    }

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = str(feature["NO"])
        item["name"] = feature["名称"].strip()
        if name_en := feature["名称_英語"]:
            # Some names have full-width spaces in them.
            item["extras"]["name:en"] = " ".join(name_en.split())
        item["addr_full"] = feature["住所"]
        # Most links lead to the home page of the city.
        item["website"] = None
        item["city"] = feature["市区町村名"]
        if phone := feature["電話番号"]:
            # Ranzan's number is written without its first hyphen.
            item["phone"] = phone.replace("049362-", "0493-62-")
        if wikidata := self.operators.get(feature["設置者"]):
            item["operator"], item["operator_wikidata"] = feature["設置者"], wikidata
        apply_category(Categories.ANTENNA, item)
        apply_yes_no(Extras.WIFI, item, True)
        item["extras"]["internet_access:ssid"] = feature["SSID"]
        yield item

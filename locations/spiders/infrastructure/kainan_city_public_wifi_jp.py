import csv

from scrapy import Spider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature


class KainanCityPublicWifiJPSpider(Spider):
    name = "kainan_city_public_wifi_jp"
    item_attributes = {"operator": "海南市", "operator_wikidata": "Q841309", "nsi_id": "N/A"}
    dataset_attributes = {
        "attribution": "required",
        "attribution:name:ja": "海南市",
        "attribution:name:en": "Kainan City",
        "attribution:website": "https://data.bodik.jp/dataset/302023_public_wireless_lan",
        "license": "Public Data License (Version 1.0)",
        "license:website": "https://www.digital.go.jp/resources/open_data/public_data_license_v1.0",
    }
    allowed_domains = ["data.bodik.jp"]
    custom_settings = {"DOWNLOAD_TIMEOUT": 120}
    start_urls = [
        "https://data.bodik.jp/ja/dataset/2cf2fa89-80c5-4e51-8100-cc1ddc49f57f/resource/1e696943-0180-4af2-8772-67f56b35e4f7/download/302023_public_wireless_lan.csv"
    ]

    def parse(self, response):
        for row in csv.DictReader(response.body.decode("cp932").splitlines()):
            item = Feature(
                ref=row["NO"],
                name=row["名称"],
                lat=row["緯度"],
                lon=row["経度"],
                addr_full=row["住所"],
                city=row["市区町村名"],
                state=row["都道府県名"],
            )
            if row["電話番号"]:
                item["phone"] = row["電話番号"]
            apply_category(Categories.ANTENNA, item)
            apply_yes_no(Extras.WIFI, item, True)
            item["extras"]["internet_access:ssid"] = row["SSID"]
            yield item

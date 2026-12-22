from datetime import date
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

# The file also lists deleted, closed, unopened and non-public lots; the official map hides them the same way
PUBLIC_INCOME_CATEGORIES = {"直営", "管理受託（固定業務委託）", "管理受託（固定＋変動委託）"}


class DParkingJPSpider(JSONBlobSpider):
    name = "d_parking_jp"
    item_attributes = {"brand": "D-Parking", "brand_wikidata": "Q117337694", "name": "Dパーキング"}
    start_urls = ["https://www.dh-parking.co.jp/data/assets/data/parking.filtered.json"]
    locations_key = "records"

    def pre_process_data(self, feature: dict) -> None:
        for key, field in feature.items():
            feature[key] = field["value"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        today = date.today().isoformat()
        cars = int(feature["四輪_時間貸"] or 0)
        motorcycles = int(feature["自動二輪_時間貸"] or 0)
        if (
            feature["論理削除フラグ"]
            or not PUBLIC_INCOME_CATEGORIES.intersection(feature["収入区分"])
            or cars + motorcycles < 1
            or feature["開設確定日"] > today
            or (feature["閉鎖日"] or today) < today
        ):
            return

        item["ref"] = feature["$id"]
        item["branch"] = feature["物件名称"]
        item["addr_full"] = feature["地図表示用_所在地"]
        item["postcode"] = feature["所在地_郵便番号"]
        item["state"] = feature["所在地_都道府県"]
        item["city"] = feature["所在地_市区町村"]
        item["lat"] = feature["緯度"] or None
        item["lon"] = feature["経度"] or None

        if cars:
            apply_category(Categories.PARKING, item)
            item["extras"]["capacity"] = str(cars)
            if motorcycles:
                item["extras"]["capacity:motorcycle"] = str(motorcycles)
        else:
            apply_category(Categories.MOTORCYCLE_PARKING, item)
            item["extras"]["capacity"] = str(motorcycles)
        apply_yes_no(Extras.FEE, item, True)
        yield item

import csv
import io

from scrapy import Spider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.licenses import Licenses


class OsakaPrefectureToiletsJPSpider(Spider):
    name = "osaka_prefecture_toilets_jp"
    item_attributes = {"nsi_id": "N/A"}
    dataset_attributes = Licenses.CCBY4.value | {
        "attribution:name:ja": "大阪府",
        "attribution:name:en": "Osaka Prefecture",
        "attribution:website": "https://data.bodik.jp/dataset/270008_barrier_free_toilet",
    }
    allowed_domains = ["data.bodik.jp"]
    custom_settings = {"DOWNLOAD_TIMEOUT": 120}
    start_urls = [
        "https://data.bodik.jp/ja/dataset/02406ca5-548b-4cc9-bff1-37c011f15f0c/resource/7fe0084f-94e1-4c4f-8010-028ea0596bfd/download/270008_public_toilet.csv"
    ]

    def parse(self, response):
        for row in csv.DictReader(io.StringIO(response.text.lstrip("\ufeff"))):
            item = Feature(
                ref=row["ID"],
                name=row["名称"],
                lat=row["緯度"],
                lon=row["経度"],
                addr_full=row["所在地_連結表記"],
                city=row["所在地_市区町村"],
                state=row["所在地_都道府県"],
            )
            apply_category(Categories.TOILETS, item)
            apply_yes_no(Extras.TOILETS_WHEELCHAIR, item, row["車椅子使用者用トイレ有無"] == "有", False)
            apply_yes_no(Extras.TOILETS_OSTOMY, item, row["オストメイト設置トイレ有無"] == "有", False)
            apply_yes_no(Extras.BABY_CHANGING_TABLE, item, row["ベビーベッド有無"] == "有", False)
            yield item

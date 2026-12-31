import csv
import io
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, DAYS_WEEKDAY, DAYS_WEEKEND, OpeningHours
from locations.items import Feature


class WakayamaCityToiletsJPSpider(Spider):
    name = "wakayama_city_toilets_jp"
    item_attributes = {"operator": "和歌山市", "operator_wikidata": "Q200747", "nsi_id": "N/A"}
    dataset_attributes = {
        "license": "Public Data License (Version 1.0)",
        "license:website": "https://www.digital.go.jp/resources/open_data/public_data_license_v1.0",
        "attribution": "required",
        "attribution:name:ja": "和歌山市",
        "attribution:name:en": "Wakayama City",
        "attribution:website": "https://data.bodik.jp/dataset/302015_public_toilet",
    }
    allowed_domains = ["data.bodik.jp"]
    start_urls = [
        "https://data.bodik.jp/ja/dataset/ac024347-8452-4f05-a274-9ba54d35c030/resource/2aa895a1-a07f-4ad1-b87d-dcf8a0f7a211/download/302015_public_toilet.csv"
    ]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for row in csv.DictReader(io.StringIO(response.text.lstrip("\ufeff"))):
            item = Feature()
            item["ref"] = row["ID"]
            item["name"] = row["名称"]
            item["extras"]["name:en"] = row["名称_英語"]
            item["lat"], item["lon"] = row["緯度"], row["経度"]
            # The source lost the first character of the district 屏風丁.
            item["addr_full"] = row["所在地_連結表記"].replace("?風丁", "屏風丁")
            item["city"] = row["所在地_市区町村"]
            item["state"] = row["所在地_都道府県"]
            # Most other notes describe office hours or closing days in free text.
            if row["利用可能時間特記事項"] == "終日":
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
            elif row["利用可能時間特記事項"] == "土、日、祝、12/29～1/3利用不可":
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_days_range(DAYS_WEEKDAY, row["利用開始時間"], row["利用終了時間"])
                item["opening_hours"].set_closed(DAYS_WEEKEND)

            apply_category(Categories.TOILETS, item)
            # An empty value means unknown.
            for column, tag in [
                ("車椅子使用者用トイレ有無", Extras.TOILETS_WHEELCHAIR),
                ("オストメイト設置トイレ有無", Extras.TOILETS_OSTOMY),
                ("乳幼児用設備設置トイレ有無", Extras.BABY_CHANGING_TABLE),
            ]:
                apply_yes_no(tag, item, row[column] == "有", row[column] != "無")
            yield item

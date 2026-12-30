import csv
import io
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature


class TochigiPrefectureOstomyToiletsJPSpider(Spider):
    name = "tochigi_prefecture_ostomy_toilets_jp"
    item_attributes = {"state": "栃木県", "nsi_id": "N/A"}
    dataset_attributes = {
        "license": "Public Data License (Version 1.0)",
        "license:website": "https://www.digital.go.jp/resources/open_data/public_data_license_v1.0",
        "attribution": "required",
        "attribution:name:ja": "栃木県",
        "attribution:name:en": "Tochigi Prefecture",
        "attribution:website": "https://data.bodik.jp/dataset/090000_ostomatetoilet",
    }
    allowed_domains = ["data.bodik.jp"]
    # The file name contains the date of the list, so the current file is looked up first.
    start_urls = ["https://data.bodik.jp/api/3/action/package_show?id=090000_ostomatetoilet"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        yield response.follow(response.json()["result"]["resources"][0]["url"], callback=self.parse_toilets)

    def parse_toilets(self, response: Response) -> Any:
        for row in csv.DictReader(io.StringIO(response.text.lstrip("\ufeff"))):
            item = Feature()
            item["ref"] = item["name"] = row["名称"]
            item["lat"], item["lon"] = row["緯度"], row["経度"]
            item["addr_full"] = row["所在地"]
            item["city"] = row["市町"]
            apply_category(Categories.TOILETS, item)
            apply_yes_no(Extras.TOILETS_OSTOMY, item, True)
            yield item

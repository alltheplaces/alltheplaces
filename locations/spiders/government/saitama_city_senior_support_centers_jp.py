import csv
import io
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_WEEKDAY, OpeningHours
from locations.items import Feature


class SaitamaCitySeniorSupportCentersJPSpider(Spider):
    name = "saitama_city_senior_support_centers_jp"
    item_attributes = {"operator": "さいたま市", "operator_wikidata": "Q134635", "nsi_id": "N/A"}
    dataset_attributes = {
        "license": "Public Data License (Version 1.0)",
        "license:website": "https://www.digital.go.jp/resources/open_data/public_data_license_v1.0",
        "attribution": "required",
        "attribution:name:ja": "さいたま市",
        "attribution:name:en": "Saitama City",
        "attribution:website": "https://opendata.pref.saitama.lg.jp/datasets/1221",
    }
    allowed_domains = ["www.city.saitama.lg.jp"]
    start_urls = ["https://www.city.saitama.lg.jp/002/003/003/001/001/p003506_d/fil/opendata.csv"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for row in csv.DictReader(io.StringIO(response.body.decode("cp932"))):
            item = Feature()
            # Each center serves one area, which stays the same when the company running it changes.
            item["ref"] = row["担当圏域"]
            item["branch"] = row["シニアサポートセンター名称"].strip()
            item["name"] = f'シニアサポートセンター {item["branch"]}'
            item["lat"], item["lon"] = row["緯度"], row["経度"]
            item["street_address"] = " ".join(row["所在地"].split())
            item["city"] = f'さいたま市{row["行政区"]}'
            item["state"] = "埼玉県"
            item["phone"] = row["連絡先"]
            # All centers close on Sundays, see
            # https://www.city.saitama.lg.jp/002/003/003/001/001/p003506.html
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS_WEEKDAY + ["Sa"], row["開始"], row["終了"])
            item["opening_hours"].set_closed("Su")
            apply_category(Categories.SOCIAL_FACILITY, item)
            item["extras"]["social_facility:for"] = "senior"
            yield item

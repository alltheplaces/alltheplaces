import re
import unicodedata
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_WEEKDAY, DAYS_WEEKEND, OpeningHours
from locations.items import Feature


class AeonBikeJPSpider(Spider):
    name = "aeon_bike_jp"
    item_attributes = {"brand": "イオンバイク", "brand_wikidata": "Q11286054"}
    start_urls = ["https://www.aeonbike.jp/pages/stores"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for store in response.xpath("//article[@data-store-item]"):
            yield response.follow(
                store.xpath('.//a[@class="aeon-store-item__more"]/@href').get(),
                callback=self.parse_store,
                cb_kwargs={"store": store},
            )

    def parse_store(self, response: Response, store) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = store.xpath("@data-store-key").get()
        item["website"] = response.url
        item["lat"] = store.xpath("@data-lat").get()
        item["lon"] = store.xpath("@data-lng").get()
        item["state"] = store.xpath("@data-prefecture").get()

        # e.g. "イオンバイク春日部店（イオン春日部店内）", "イオンバイク徳島店（閉店）"
        title, note = re.fullmatch(r"(.+?)(?:（(.+)）)?", response.xpath("//h1/text()").get()).groups()
        if note == "閉店":
            return
        if note and note.endswith("内"):
            item["located_in"] = note.removesuffix("内")
        item["name"] = "サイクルショップ" if title.startswith("サイクルショップ") else "イオンバイク"
        item["branch"] = title.removeprefix(item["name"])

        data = {
            row.xpath("normalize-space(./dt)").get(): row.xpath("normalize-space(./dd)").get()
            for row in response.xpath('//dl[@class="aeon-store-table"]/div')
        }
        item["postcode"], item["addr_full"] = data["住所"].removeprefix("〒").split(" ", 1)
        item["phone"] = data.get("電話")

        # Hours with notes, e.g. winter hours or closed days, are left out
        hours = re.sub(r"\s", "", unicodedata.normalize("NFKC", data["営業時間"])).replace("～", "~")
        time = r"(\d+:\d+)~(\d+:\d+)"
        if m := re.fullmatch(time, hours):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *m.groups())
        elif m := re.fullmatch(f"【平日】{time}【土・日・祝日】{time}", hours):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS_WEEKDAY, m.group(1), m.group(2))
            item["opening_hours"].add_days_range(DAYS_WEEKEND, m.group(3), m.group(4))

        apply_category(Categories.SHOP_BICYCLE, item)
        yield item

import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class SundayJPSpider(Spider):
    name = "sunday_jp"
    item_attributes = {"brand": "サンデー", "brand_wikidata": "Q11305734"}
    start_urls = ["https://www.sunday.co.jp/stores"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        # Other sections are Aeon Supercenters and Sunday's small pet, car and trade shop chains
        for store_format in ["ホームセンター", "ホームマート"]:
            links = response.xpath(f'//section[h2="{store_format}"]//li[@class="stores-list__item"]/a')
            yield from response.follow_all(links, callback=self.parse_store, cb_kwargs={"store_format": store_format})

    def parse_store(self, response: Response, store_format: str) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.url.rsplit("/", 1)[-1]
        item["website"] = response.url
        item["name"] = "サンデーホームマート" if store_format == "ホームマート" else "サンデー"
        item["branch"] = response.xpath("//h1/text()").get().removeprefix("ホームマート")
        data = {
            dl.xpath("./dt/text()").get(): dl.xpath("./dd") for dl in response.xpath('//div[@class="store-info"]/dl')
        }
        item["postcode"] = data["所在地"].xpath('./span[@class="store-info__post"]/text()').get().removeprefix("〒")
        item["addr_full"] = data["所在地"].xpath("./text()").get()
        item["phone"] = data["電話番号"].xpath("./text()").get()

        # e.g. "8:00〜20:00(ペット生体･トリミング･ペットホテル10:00〜19:00)"; times in brackets are for service counters
        ranges = re.findall(r"(\d+:\d+)[〜～](\d+:\d+)", data["営業時間"].xpath("./text()").get())
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_days_range(DAYS, *ranges[0])

        extract_google_position(item, response.xpath('//div[@class="store-access"]'))
        apply_category(Categories.SHOP_DOITYOURSELF, item)
        yield item

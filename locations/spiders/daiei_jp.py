import re
from copy import deepcopy
from typing import Any, Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.google_url import extract_google_position
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines

BANNERS = {
    "daiei": {"brand": "ダイエー", "brand_wikidata": "Q11316644"},
    "gourmetcity": {"brand": "グルメシティ", "brand_wikidata": "Q11300647"},
    "kohyo": {"brand": "KOHYO", "brand_wikidata": "Q11388498"},
    "maxvalu": {"brand": "マックスバリュ", "brand_wikidata": "Q11340427"},
    "maxvaluex": {"brand": "マックスバリュ", "brand_wikidata": "Q11340427"},
    "aeonfoodstyle": {"brand": "イオンフードスタイル", "brand_wikidata": "Q11340442"},
    "foodstyle": {"brand": "FoodStyle"},
    "codeli": {"brand": "CoDeli"},
}


class DaieiJPSpider(Spider):
    name = "daiei_jp"
    item_attributes = {"operator": "ダイエー", "operator_wikidata": "Q3543891"}
    start_urls = ["https://www.daiei.co.jp/stores/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for store in response.xpath('//div[@class="storeList__item"]'):
            banner = store.xpath('./div[contains(@class, "store_ico")]/@class').get().split()[-1]
            if banner not in BANNERS:
                # One shopping centre is listed without a supermarket banner
                continue
            link = store.xpath('.//div[@class="store__name"]/a')
            item = Feature(deepcopy(BANNERS[banner]))
            item["website"] = link.xpath("./@href").get()
            item["ref"] = item["website"].rstrip("/").rsplit("/", 1)[-1]
            item["name"] = " ".join(link.xpath("./text()").get().split())
            yield Request(item["website"], callback=self.parse_store, cb_kwargs={"item": item})

    def parse_store(self, response: Response, item: Feature) -> Iterable[Feature]:
        data = {
            row.xpath("./dt/text()").get(): row.xpath("./dd")
            for row in response.xpath('//div[@id="storedata"]/following-sibling::div//dl[@class="store__data"]')
        }
        lines = data["住所"].xpath("./text()").getall()
        if lines[0].startswith("〒"):
            item["postcode"] = lines.pop(0).removeprefix("〒")
        item["addr_full"] = merge_address_lines(lines)
        item["phone"] = data["電話番号"].xpath('./span[@class="pc"]/text()').get()
        if parking := data.get("駐車場"):
            apply_yes_no(Extras.PARKING, item, parking.xpath('./span[@class="pc"]/text()').get() == "あり")
        if hours := data.get("営業時間"):
            item["opening_hours"] = self.parse_hours(hours.xpath("string()").get())
        extract_google_position(item, response.xpath('//div[@id="Map"]'))
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

    @staticmethod
    def parse_hours(text: str) -> OpeningHours | None:
        # e.g. "（1F食品）24時間営業／（2F日用品）10:00～20:00", "7:00～22:00／（日・祝）7:00～20:00",
        # "9:00～22:00　※毎週日曜日は8:30開店". The first segment is the food floor; notes after "※",
        # a line break or an ideographic space are for counters, pharmacies and tenants.
        if "開店" in text:
            return None
        segments = re.split(r"[\n※　]", text.replace("〜", "～"))[0].split("／")
        oh = OpeningHours()
        days = DAYS
        for segment in segments[1:]:
            if m := re.search(r"（([日土祝・]+)）", segment):
                other_days = ["Sa", "Su"] if "土" in m.group(1) else ["Su"]
                days = [day for day in DAYS if day not in other_days]
                for start, end in re.findall(r"(\d+:\d+)～(\d+:\d+)", segment):
                    oh.add_days_range(other_days, *[f"{int(t[:-3]) % 24}{t[-3:]}" for t in (start, end)])
        main = re.sub(r"（[^）]*）", "", segments[0]).strip()
        if main.startswith("24時間"):
            oh.add_days_range(days, "00:00", "23:59")
        elif m := re.fullmatch(r"(\d+:\d+)～(\d+:\d+)", main):
            # "25:00" means 01:00 the next day
            oh.add_days_range(days, *[f"{int(t[:-3]) % 24}{t[-3:]}" for t in m.groups()])
        else:
            return None
        return oh

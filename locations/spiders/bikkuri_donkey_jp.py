import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Extras, PaymentMethods, apply_yes_no, map_payment
from locations.hours import DAYS, OpeningHours
from locations.items import Feature

FLAGS = {
    "wifi": Extras.WIFI,
    "delivery": Extras.DELIVERY,
    "takeout": Extras.TAKEAWAY,
    "baby_sheet": Extras.BABY_CHANGING_TABLE,
    "consent_seat": "socket:nema_1_15",
}
PAYMENTS = {
    "交通系ICカード": PaymentMethods.ICSF,
    "楽天Edy": PaymentMethods.EDY,
    "d払い": PaymentMethods.D_BARAI,
    "楽天ペイ": PaymentMethods.RAKUTEN_PAY,
}


class BikkuriDonkeyJPSpider(Spider):
    name = "bikkuri_donkey_jp"
    item_attributes = {"brand": "びっくりドンキー", "brand_wikidata": "Q11276815"}
    # Every prefecture page lists all shops and filters them client-side
    start_urls = ["https://www.bikkuri-donkey.com/shop/?from=shop&pref=tokyo"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for shop in response.xpath('//div[contains(@class, "shop_wrap")]'):
            name = shop.xpath(".//h4/text()").get()
            # The list also has one ハンバーグのベル restaurant, a different brand
            if name.startswith("ハンバーグのベル"):
                continue
            item = Feature()
            item["ref"] = shop.xpath("@name").get()
            item["lat"], item["lon"] = shop.xpath("@data-latlng").get().split(",")
            item["phone"] = shop.xpath(".//strong/text()").get()
            if name.startswith("ポケットキッチン"):
                # A smaller format with its own name, so NSI's name:en/name:ja would be wrong
                item["name"] = item["extras"]["name:ja"] = "ポケットキッチン"
                item["extras"]["name:en"] = ""
                item["branch"] = name.removeprefix("ポケットキッチン")
            else:
                item["branch"] = name
            for flag in shop.xpath("@data-search").get().strip("_").split("__"):
                if flag in FLAGS:
                    apply_yes_no(FLAGS[flag], item, True)
            yield response.follow(shop.xpath("./a/@href").get(), self.parse_shop, cb_kwargs={"item": item})

    def parse_shop(self, response: Response, item: Feature) -> Iterable[Feature]:
        item["website"] = response.url
        item["addr_full"] = response.xpath('//h4[text()="住所"]/following-sibling::p[1]/text()').get()

        hours = response.xpath('//h4[text()="営業時間"]/following-sibling::p[1]/text()').get("")
        # The first line holds the daily hours, e.g. "7:00～深夜0:00 (LO 23:30)"
        if m := re.match(r"(\d{1,2}:\d\d)～(?:深夜|翌)?(\d{1,2}:\d\d)", hours.strip()):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *m.groups())

        for heading in ("クレジットカード", "電子マネー", "QRコード決済"):
            for method in response.xpath(f'//h4[text()="{heading}"]/following-sibling::p[1]/text()').get("").split("/"):
                method = method.strip()
                if method in PAYMENTS:
                    apply_yes_no(PAYMENTS[method], item, True)
                else:
                    map_payment(item, method.upper(), PaymentMethods)
        yield item

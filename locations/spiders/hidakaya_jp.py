import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Extras, PaymentMethods, apply_yes_no, map_payment
from locations.hours import DAYS, DAYS_JP, OpeningHours
from locations.items import Feature

PAYMENT_METHODS = {
    "d払い": PaymentMethods.D_BARAI,
    "メルペイ": PaymentMethods.MERPAY,
    "We Chat Pay": PaymentMethods.WECHAT,
    "Ali Pay": PaymentMethods.ALIPAY,
    "QUIC Pay": PaymentMethods.QUICPAY,
    "銀聯（ギンレン）": PaymentMethods.UNIONPAY,
    "交通系電子マネー": PaymentMethods.ICSF,
    "イオンPay": PaymentMethods.AEON_PAY,
    "Jcoin": PaymentMethods.J_COIN_PAY,
    "楽天Pay": PaymentMethods.RAKUTEN_PAY,
}


class HidakayaJPSpider(Spider):
    name = "hidakaya_jp"
    item_attributes = {"brand": "日高屋", "brand_wikidata": "Q11326050"}
    allowed_domains = ["hidakaya.hiday.co.jp"]
    start_urls = ["https://hidakaya.hiday.co.jp/hits/ja/shop/1/list.html"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for url in response.xpath('//a[contains(@href, "/detail/")]/@href').getall():
            yield response.follow(url.split("?")[0], callback=self.parse_store)

    def parse_store(self, response: Response) -> Any:
        item = Feature()
        item["ref"] = re.search(r"/detail/(\d+)\.html", response.url).group(1)
        item["branch"] = (
            response.xpath('normalize-space(//nav[@class="breadcrumb"]//li[last()])').get().removeprefix("日高屋 ")
        )
        address = response.xpath('normalize-space(//th[text()="所在地"]/following-sibling::td[1])').get("")
        if postcode := re.match(r"〒\s*(\d{3})-?(\d{4})\s*", address):
            item["postcode"] = "-".join(postcode.groups())
            address = address[postcode.end() :]
        item["addr_full"] = address
        item["phone"] = response.xpath('normalize-space(//td[@class="tel"])').get()
        item["website"] = response.url

        if lat := re.search(r"var gIdo = ([-\d.]+);", response.text):
            item["lat"] = lat.group(1)
        if lon := re.search(r"var gKeido = ([-\d.]+);", response.text):
            item["lon"] = lon.group(1)

        item["opening_hours"] = OpeningHours()
        for row in response.xpath('//th[text()="営業時間"]/ancestor::table[1]//td/text()').getall():
            if hours := re.search(r"(\S+曜日)\s+(\d{1,2}:\d{2})-(翌)?(\d{1,2}:\d{2})", row.replace("\xa0", " ")):
                day, open_time, next_day, close_time = hours.groups()
                if (day := DAYS_JP.get(day)) is None:
                    continue
                if next_day:
                    # Split "00:00-翌00:30" here, as add_range reads it as a 30 minute opening
                    item["opening_hours"].add_range(day, open_time, "24:00")
                    if close_time != "00:00":
                        item["opening_hours"].add_range(DAYS[(DAYS.index(day) + 1) % 7], "00:00", close_time)
                else:
                    item["opening_hours"].add_range(day, open_time, close_time)

        for payment in response.xpath('//ul[@class="cashless_icon"]//img/@alt').getall():
            if tag := PAYMENT_METHODS.get(payment.strip()):
                apply_yes_no(tag, item, True)
            else:
                map_payment(item, payment.strip().lower(), PaymentMethods)
        services = response.xpath('//th[text()="サービス"]/following-sibling::td[1]//img/@alt').getall()
        apply_yes_no(Extras.DELIVERY, item, bool(services))
        apply_yes_no(Extras.TAKEAWAY, item, response.xpath('//th[text()="テイクアウト"]/following-sibling::td[1]//img'))
        keywords = response.xpath('//nav[@class="tag_search03"]//input[@checked]/following-sibling::label/span/text()')
        apply_yes_no(Extras.PARKING, item, "駐車場あり" in keywords.getall())
        apply_yes_no(Extras.SMOKING_AREA, item, "喫煙ブース" in keywords.getall())

        yield item

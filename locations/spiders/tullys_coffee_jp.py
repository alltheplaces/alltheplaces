from typing import Any, Iterable

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS_JP, OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider

FEATURES = {
    "PayPay": PaymentMethods.PAYPAY,
    "メルペイ": PaymentMethods.MERPAY,
    "WeChat Pay": PaymentMethods.WECHAT,
    "Alipay": PaymentMethods.ALIPAY,
    "au PAY": PaymentMethods.AU_PAY,
    "d払い": PaymentMethods.D_BARAI,
    "楽天ペイ": PaymentMethods.RAKUTEN_PAY,
    "iD": PaymentMethods.ID,
    "QUICPay": PaymentMethods.QUICPAY,
    "楽天Edy": PaymentMethods.EDY,
    "交通系電子マネー": PaymentMethods.ICSF,
    "ApplePay": PaymentMethods.APPLE_PAY,
    "VISAカード": PaymentMethods.VISA,
    "MasterCard": PaymentMethods.MASTER_CARD,
    "JCBカード": PaymentMethods.JCB,
    "AMERICAN EXPRESS": PaymentMethods.AMERICAN_EXPRESS,
    "Diners Club": PaymentMethods.DINERS_CLUB,
    "DISCOVER": PaymentMethods.DISCOVER_CARD,
    "出前館": Extras.DELIVERY,
    "Uber Eats": Extras.DELIVERY,
    "ドライブスルー": Extras.DRIVE_THROUGH,
    "Tully’s Wi-Fi": Extras.WIFI,
    "キッズスペース": Extras.KIDS_AREA,
    "喫煙専用室あり（飲食不可)": Extras.SMOKING_AREA,
    "加熱式たばこ専用室あり（飲食可）": Extras.SMOKING_AREA,
    "飲食可能喫煙室あり（飲食可）": Extras.SMOKING_AREA,
}


class TullysCoffeeJPSpider(CrawlSpider, StructuredDataSpider):
    name = "tullys_coffee_jp"
    item_attributes = {"brand": "タリーズコーヒー", "brand_wikidata": "Q3541983"}
    start_urls = ["https://shop.tullys.co.jp/all"]
    rules = [Rule(LinkExtractor(allow=r"/detail/\d+$"), callback="parse_sd")]
    wanted_types = ["LocalBusiness"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["ref"] = item["website"] = response.url
        item["branch"] = item.pop("name").removeprefix("タリーズコーヒー").strip()

        oh = OpeningHours()
        for line in response.css(".business-hour__detail span::text").getall():
            day, hours = line.split()
            if "～" in hours:
                oh.add_range(DAYS_JP[day], *hours.split("～"))
        item["opening_hours"] = oh

        for feature in response.css(".logo-section__item__name ::text").getall():
            if tag := FEATURES.get(feature.strip()):
                apply_yes_no(tag, item, True)
            elif feature.strip() == "禁煙":
                apply_yes_no(Extras.SMOKING, item, False, False)

        apply_category(Categories.COFFEE_SHOP, item)
        yield item

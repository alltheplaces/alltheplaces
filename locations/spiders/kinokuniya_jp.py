import re
from typing import Any, Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, PaymentMethods, apply_category, apply_yes_no, map_payment
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider

ASAHIYA = {"brand": "旭屋書店", "brand_wikidata": "Q11511670", "name": "旭屋書店"}

PAYMENT_METHODS = {
    "現金": PaymentMethods.CASH,
    "デビットカード": PaymentMethods.DEBIT_CARDS,
    "UnionPay(QRコード決済)": PaymentMethods.UNIONPAY,
    "ゆうちょPay": PaymentMethods.YUCHO_PAY,
    "J-Coin Pay": PaymentMethods.J_COIN_PAY,
    "イオンペイ": PaymentMethods.AEON_PAY,
    "銀聯(カード)": PaymentMethods.UNIONPAY,
    "交通系電子マネー": PaymentMethods.ICSF,
    "楽天Edy": PaymentMethods.EDY,
    "d払い": PaymentMethods.D_BARAI,
    "楽天ペイ": PaymentMethods.RAKUTEN_PAY,
    "QUOカードPay": PaymentMethods.QUO_PAY,
    "メルペイ": PaymentMethods.MERPAY,
    "WeChat Pay": PaymentMethods.WECHAT,
    "銀行Pay": PaymentMethods.BANK_PAY,
    "Discoverカード": PaymentMethods.DISCOVER_CARD,
}


class KinokuniyaJPSpider(SitemapSpider, StructuredDataSpider):
    name = "kinokuniya_jp"
    item_attributes = {"brand": "紀伊國屋書店", "brand_wikidata": "Q703227"}
    allowed_domains = ["store.kinokuniya.co.jp"]
    sitemap_urls = ["https://store.kinokuniya.co.jp/store-sitemap.xml"]
    sitemap_rules = [(r"/store/([^/]+)/$", "parse_sd")]
    wanted_types = ["BookStore"]
    search_for_twitter = False

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        for rule in ld_data.get("openingHoursSpecification", []):
            if "dayOfWeek" in rule:
                rule["dayOfWeek"] = [day.replace("Thuesday", "Tuesday") for day in rule["dayOfWeek"]]

    def extract_payment_accepted(self, item: Feature, response: TextResponse, ld_item: dict) -> None:
        # "…※UCカード等一部を除く、※Apple Pay、Google Payもご利用いただけます"
        for payment in re.split(r"、|※|も", ld_item.get("paymentAccepted", "")):
            if tag := PAYMENT_METHODS.get(payment):
                apply_yes_no(tag, item, True)
            else:
                map_payment(item, payment.lower(), PaymentMethods)

    def post_process_item(
        self, item: Feature, response: TextResponse, ld_data: dict, **kwargs: Any
    ) -> Iterable[Feature]:
        # Closed stores keep their page, with the status "9月30日をもって閉店いたしました" in place of today's hours.
        # A notice of a future closure ("閉店いたします") is kept.
        status = response.xpath('string(//div[@class="openDate"]/p[contains(@class, "status")])').get("")
        if re.search(r"閉店(?:いた)?しました", status):
            return

        name = item.pop("name")
        if name.startswith("旭屋書店"):
            item.update(ASAHIYA)
            apply_category(Categories.SHOP_BOOKS, item)
            item["branch"] = name.removeprefix("旭屋書店")
        elif name.startswith("紀伊國屋書店"):
            item["branch"] = name.removeprefix("紀伊國屋書店")
        elif name.startswith("紀伊國屋"):
            # 紀伊國屋ホール and 紀伊國屋サザンシアター are theatres
            return
        elif name.startswith("Books Kinokuniya"):
            # "Books Kinokuniya Tokyo （洋書専門店）"
            item["branch"] = name.removeprefix("Books Kinokuniya").split("（")[0]
        else:
            item["branch"] = name

        address = ld_data["address"]
        locality, street = address["addressLocality"], address["streetAddress"]
        item["addr_full"] = address["addressRegion"] + locality + street
        # Some stores put the town and block number in addressLocality
        if re.search(r"\d", locality) or re.match(r"\d", street):
            item.pop("city", None)
            item.pop("street_address", None)
        yield item

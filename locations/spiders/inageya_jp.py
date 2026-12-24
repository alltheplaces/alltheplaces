import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines

# The site shows these as images without alt text
PAYMENT_ICONS = {
    "credit01": PaymentMethods.VISA,
    "credit02": PaymentMethods.MASTER_CARD,
    "credit03": PaymentMethods.JCB,
    "credit04": PaymentMethods.AMERICAN_EXPRESS,
    "credit05": PaymentMethods.DINERS_CLUB,
    "credit07": PaymentMethods.UNIONPAY,
    "credit08": PaymentMethods.SUICA,
    "credit09": PaymentMethods.PASMO,
    "credit10": PaymentMethods.PAYPAY,
    "credit11": PaymentMethods.D_BARAI,
    "credit12": PaymentMethods.LINE_PAY,
    "credit13": PaymentMethods.AU_PAY,
    "credit14": PaymentMethods.RAKUTEN_PAY,
    "credit15": PaymentMethods.MERPAY,
    "credit16": PaymentMethods.AEON_PAY,
    "credit17": PaymentMethods.QUO_PAY,
}


class InageyaJPSpider(Spider):
    name = "inageya_jp"
    item_attributes = {"brand": "いなげや", "brand_wikidata": "Q17193392"}
    allowed_domains = ["stores.inageya.co.jp"]
    start_urls = ["https://stores.inageya.co.jp/"]
    store_formats = {"ina21": "いなげやina21", "bloomingbloomy": "blooming bloomy"}

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for url in response.xpath('//a[contains(@href, "store/?s=")]/@href').getall():
            yield response.follow(url, callback=self.parse_store)

    def parse_store(self, response: Response) -> Any:
        if not (store := response.xpath("//comment[@store_name]")):
            return
        item = Feature()
        item["ref"] = store.xpath("@local_store_code").get()
        branch = store.xpath("@store_name").get().removeprefix("いなげや")
        item["name"] = "いなげや"
        for prefix, name in self.store_formats.items():
            if branch.startswith(prefix):
                item["name"] = name
                branch = branch.removeprefix(prefix)
        item["branch"] = branch
        item["lat"] = store.xpath("@store_lat").get()
        item["lon"] = store.xpath("@store_lng").get()
        address = response.xpath('//dt[text()="住所"]/following-sibling::dd[1]/text()').getall()
        if address and (postcode := re.fullmatch(r"〒\s*(\d{3}-\d{4})", address[0].strip())):
            item["postcode"] = postcode.group(1)
            address = address[1:]
        item["addr_full"] = merge_address_lines(address)
        item["phone"] = response.xpath('normalize-space(//dt[text()="TEL"]/following-sibling::dd[1])').get()
        item["website"] = response.url

        hours = response.xpath('normalize-space(//dt[text()="営業時間"]/following-sibling::dd[1]//text())').get("")
        if times := re.fullmatch(r"(\d{1,2}:\d{2})\s*[～〜~-]\s*(\d{1,2}:\d{2})", hours):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *times.groups())

        if parking := response.xpath('normalize-space(//dt[text()="駐車場"]/following-sibling::dd[1])').get():
            apply_yes_no(Extras.PARKING, item, parking != "なし", False)
        for icon in response.xpath('//div[@id="credit"]//img/@src').re(r"icon_(credit\d+)_on"):
            if tag := PAYMENT_ICONS.get(icon):
                apply_yes_no(tag, item, True)
        services = response.xpath('//div[@id="service"]//img/@src').re(r"icon_(service\d+)_on")
        apply_yes_no(Extras.ATM, item, "service03" in services)
        # Delivery of purchases, OniGO, Wolt and Uber Eats
        apply_yes_no(Extras.DELIVERY, item, bool({"service06", "service11", "service12", "service13"} & set(services)))

        apply_category(Categories.SHOP_SUPERMARKET, item)

        yield item

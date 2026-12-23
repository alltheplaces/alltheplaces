import re
from typing import Any, Iterable

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no, map_payment
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider

PAYMENT_METHODS = {
    "MASTER": PaymentMethods.MASTER_CARD,
    "交通系IC": PaymentMethods.ICSF,
    "楽天edy": PaymentMethods.EDY,
}
FACILITIES = {
    "Wi-Fiあり": Extras.WIFI,
    "喫煙ブースあり": Extras.SMOKING_AREA,
    "車椅子でトイレ利用可": Extras.TOILETS_WHEELCHAIR,
}


class KagonoyaJPSpider(StructuredDataSpider):
    name = "kagonoya_jp"
    item_attributes = {"brand": "かごの屋", "brand_wikidata": "Q122661918"}
    allowed_domains = ["kagonoya.food-kr.com"]
    start_urls = ["https://kagonoya.food-kr.com/robots.txt"]
    wanted_types = ["Restaurant"]
    drop_attributes = {"image"}
    search_for_twitter = False
    search_for_facebook = False

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        # Each store is a WordPress subsite whose sitemap is listed in robots.txt
        for store_id in re.findall(
            r"^Sitemap: https://kagonoya\.food-kr\.com/(\d+)/sitemap_index\.xml$", response.text, re.M
        ):
            yield Request(f"https://kagonoya.food-kr.com/{store_id}/", callback=self.parse_sd)

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        # "+81050-1807-5653"
        # Some are followed by "自動音声受付" (automated reception), which is not part of the number
        ld_data["telephone"] = ld_data["telephone"].removeprefix("+81").removesuffix("自動音声受付").strip()
        # "ja"
        ld_data["address"].pop("addressCountry")

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        # Some subsites are for the operator's other brands, some of them with an empty name
        if not (branch := re.search(r"かごの[屋や]\s*(.+)", item.pop("name") or "")):
            return
        item["branch"] = branch.group(1)
        item["ref"] = response.url.split("/")[-2]

        if parking := response.xpath('normalize-space(//dt[text()="駐車場"]/following-sibling::dd[1])').get():
            apply_yes_no(Extras.PARKING, item, parking != "なし", False)
        for payment in response.xpath('//dt[text()="お支払い方法"]/following-sibling::dd[1]//li/text()').getall():
            if tag := PAYMENT_METHODS.get(payment):
                apply_yes_no(tag, item, True)
            else:
                map_payment(item, payment.lower(), PaymentMethods)
        facilities = response.xpath('//dt[text()="設備"]/following-sibling::dd[1]/text()').getall()
        facilities = [facility.strip() for facility in facilities]
        for facility in facilities:
            if tag := FACILITIES.get(facility):
                apply_yes_no(tag, item, True)
        if "禁煙" in facilities and "喫煙ブースあり" not in facilities:
            apply_yes_no(Extras.SMOKING, item, False, False)

        # NSI lists this brand by region only, so its tags are not applied by the NSI pipeline
        apply_category(Categories.RESTAURANT, item)
        item["extras"]["cuisine"] = "japanese"

        yield item

import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class KubotaJPSpider(JSONBlobSpider):
    name = "kubota_jp"
    item_attributes = {"brand": "クボタ", "brand_wikidata": "Q1514221"}
    start_urls = ["https://jp.locator.kubota.com/api/poi?extra_fields=TEL%09FAX%09Website URL%09Postal code&area1=日本"]

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature.pop("extra_fields"))

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # "-9999-" keys are independent, mostly multi-brand dealers
        if "-9999-" in feature["key"]:
            return
        # Offices, warehouses, departments and support centres of the regional Kubota sales companies
        if re.search(r"(事務所|(物流|業務|部品|整備|支援)センター|本社|支社|歴史館|部|課|\))$", feature["name"]):
            return

        item["ref"] = feature["key"]
        item["postcode"] = feature["Postal code"].lstrip("\ufeff〒")
        item["website"] = feature["Website URL"]
        item["extras"]["fax"] = feature["FAX"]
        apply_category(Categories.SHOP_TRADE, item)
        apply_category(Categories.TRADE_AGRICULTURAL_EQUIPMENT, item)
        yield item

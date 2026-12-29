from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider
from locations.user_agents import BROWSER_DEFAULT


class HigoBankJPSpider(LocationCloudSpider):
    name = "higo_bank_jp"
    item_attributes = {
        "brand": "肥後銀行",
        "brand_wikidata": "Q11611586",
        "extras": {"brand:en": "Higo Bank", "brand:ja": "肥後銀行"},
    }
    api_endpoint = "https://pkg.navitime.co.jp/higobank/api/proxy2/shop/list"
    additional_args = "&category=01.02"
    website_formatter = "https://pkg.navitime.co.jp/higobank/spot/detail?code={}"
    custom_settings = {
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "application/json,text/plain,*/*",
            "Accept-Language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": "https://pkg.navitime.co.jp/higobank/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "User-Agent": BROWSER_DEFAULT,
        },
    } 

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        if not source_feature.get("categories"):
            return

        if phone := source_feature.get("phone"):
            item["phone"] = phone

        match source_feature["categories"][0]["code"]:
            case "01":
                apply_category(Categories.BANK, item)
            case "02":
                apply_category(Categories.ATM, item)
            case _:
                return

        item["branch"] = source_feature.get("name", "")

        yield item

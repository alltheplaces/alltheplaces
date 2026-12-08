from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, Sells, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

SERVICES = {
    "ATM": Extras.ATM,
    "コピー": Extras.COPYING,
    "免税取扱い": Extras.DUTY_FREE,
    "買上商品配達": Extras.DELIVERY,
    "酒": Sells.ALCOHOL,
    "たばこ": Sells.TOBACCO,
    "駐車場": Extras.PARKING,
}


class CreateSdJPSpider(CanlySpider):
    name = "create_sd_jp"
    api_endpoint = "https://api.site.can-ly.com/v2/directories/29/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return

        name = feature["nameKanji"]
        if feature["brand"]["name"] == "クリエイト薬局":
            # A few pharmacies the group took over keep their own name, e.g. "こぐま薬局八王子南口店".
            pharmacy, _, branch = name.partition("薬局")
            item["name"] = f"{pharmacy}薬局"
            if item["name"] == "クリエイト薬局":
                item["brand"], item["brand_wikidata"] = "クリエイト薬局", "Q115682176"
            apply_category(Categories.PHARMACY, item)
            apply_yes_no(Extras.DISPENSING, item, True)
        else:
            item["brand"], item["brand_wikidata"] = "クリエイトSD", "Q117337754"
            # Cremo is the group's cosmetics-led drugstore format.
            item["name"] = "Cremo" if name.startswith("Cremo") else "クリエイトSD"
            branch = name
            for prefix in ("クリエイトS・D", "クリエイトＳ・Ｄ", "Cremo"):
                branch = branch.removeprefix(prefix)
            apply_category(Categories.SHOP_CHEMIST, item)
        item["branch"] = branch.strip().removesuffix("店") or None
        item["website"] = f"https://store.create-sd.co.jp/detail/{feature['storeCode']}/"
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            match content["title"]:
                case "サービス":
                    for entry in content["checkBoxComposite"]["items"]:
                        if tag := SERVICES.get(entry["text"]):
                            apply_yes_no(tag, item, entry["checked"], apply_positive_only=False)
                # Only drugstores with a dispensing counter list the pharmacy notices.
                case "薬局情報":
                    apply_yes_no(Extras.DISPENSING, item, True)
        yield item

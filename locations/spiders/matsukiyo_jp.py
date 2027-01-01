import re
import unicodedata
from collections import defaultdict
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, PaymentMethods, Sells, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.user_agents import FIREFOX_LATEST

DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


class MatsukiyoJPSpider(Spider):
    name = "matsukiyo_jp"
    custom_settings = {
        "DEFAULT_REQUEST_HEADERS": {
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Accept-Language": "ja",
            "Connection": "keep-alive",
            "Referer": "https://www.matsukiyococokara-online.com/map/search",
            "user-agent": FIREFOX_LATEST,
        }
    }
    start_urls = ["https://www.matsukiyococokara-online.com/map/s3/json/stores.json"]
    allowed_domains = ["www.matsukiyococokara-online.com"]
    requires_proxy = True
    country_code = "JP"

    def parse(self, response: Response, **kwargs: Any) -> Any:
        branches = defaultdict(list)
        for item, dispensing_hours in self.parse_stores(response):
            if not item.get("addr_full") or not item.get("branch"):
                yield item
                continue

            branch = unicodedata.normalize("NFKC", item["branch"]).strip()
            address = unicodedata.normalize("NFKC", item["addr_full"])
            street, _, building = address.partition(" ")
            street = street.removesuffix("号").removesuffix("番地")
            building = building.replace("地下", "B").replace("階", "F").replace(" ", "")
            floor = re.findall(r"B?\d+F", building)
            unit = re.findall(r"(\d+(?:-\d+)*)号?$", building)
            name = re.sub(r"\(.*?\)|B?\d+F|\d+(?:-\d+)*号?$", "", building).removesuffix("内")
            key = item.get("brand"), street, name, branch.removesuffix("店").removesuffix("薬局")
            branches[key].append((item, floor, unit, dispensing_hours))

        for entries in branches.values():
            items, floors, units, dispensing = zip(*entries)
            if len(items) != 2 or any(a and b and a != b for a, b in (floors, units)):
                yield from items
                continue

            pharmacies = [item for item in items if item["extras"]["dispensing"] == "yes"]
            if len(pharmacies) == 2:
                pharmacies = [item for item in pharmacies if "phone:pharmacy" in item["extras"]]
            if len(pharmacies) != 1:
                yield from items
                continue

            pharmacy = pharmacies[0]
            chemist = items[1] if pharmacy is items[0] else items[0]
            extras = chemist["extras"]
            if extras["dispensing"] == "yes":
                del extras["amenity"]
                apply_category(Categories.SHOP_CHEMIST, chemist)
            extras["dispensing"] = "yes"
            extras["website:pharmacy"] = pharmacy["website"]
            if phone := pharmacy["extras"].get("phone:pharmacy") or pharmacy.get("phone"):
                extras["phone:pharmacy"] = phone
            if fax := pharmacy["extras"].get("fax"):
                extras["fax:pharmacy"] = fax
            if hours := dispensing[items.index(pharmacy)] or pharmacy["opening_hours"]:
                extras["opening_hours:pharmacy"] = hours.as_opening_hours()
            yield chemist

    def parse_stores(self, response: Response):
        for store in response.json():

            item = DictParser.parse(store)

            match store["icon"]:
                case 1:
                    item.update({"brand": "マツモトキヨシ", "brand_wikidata": "Q8014776"})
                case 3:
                    item.update({"brand": "matsukiyoLAB", "brand_wikidata": "Q8014776"})
                case 4:
                    item.update({"brand": "ファミリードラッグ"})
                case 9:
                    item.update({"brand": "petit madoca"})
                case 12:
                    item.update({"brand": "くすりのラブ", "brand_wikidata": "Q11347308"})
                case 14:
                    item.update({"brand": "シメノドラッグ", "brand_wikidata": "Q11588146"})
                case 15:
                    item.update({"brand": "ダルマ", "brand_wikidata": "Q11317431"})
                case 16:
                    item.update({"brand": "ぱぱす", "brand_wikidata": "Q11276061"})
                case 17:
                    item.update({"brand": "ヘルスバンク", "brand_wikidata": "Q11522264"})
                case 18:
                    item.update({"brand": "ミドリ薬品"})
                case 19:
                    item.update({"brand": "ココカラファイン", "brand_wikidata": "Q11301948"})
                case 30:
                    item.update({"brand": "ココカラファイン", "brand_wikidata": "Q11301948"})
                case 31:
                    item.update({"brand": "セイジョー", "brand_wikidata": "Q11314133"})
                case 32:
                    item.update({"brand": "ドラッグセガミ", "brand_wikidata": "Q11301949"})
                case 33:
                    item.update({"brand": "ジップドラッグ", "brand_wikidata": "Q11309539"})
                case 34:
                    item.update({"brand": "ライフォート", "brand_wikidata": "Q11346469"})
                case 35:
                    item.update({"brand": "クスリのコダマ", "brand_wikidata": "Q11302198"})
                case 36:
                    item.update({"brand": "ココカラファインイズミヤ"})
                case 37:
                    item.update({"brand": "クスリ岩崎チェーン"})

            if store["businesshours"][2] == "1":
                oh = OpeningHours()
                oh.add_days_range(DAYS, "00:00", "23:59")
            else:
                prefix = "store" if any(store[f"store_open_time_{key}"] for key in DAY_KEYS) else "dispensing"
                oh = self.parse_hours(store, prefix)
            item["opening_hours"] = oh

            if store["services"][4] == "1":
                apply_category(Categories.PHARMACY, item)
                item["extras"]["dispensing"] = "yes"
            else:
                apply_category(Categories.SHOP_CHEMIST, item)
                item["extras"]["dispensing"] = "no"

            apply_yes_no("sells:baby_goods", item, store["products"][12] == "1")
            apply_yes_no(Sells.PET_SUPPLIES, item, store["products"][13] == "1")
            if store["products"][14] == "1":
                item["extras"]["medical_supply"] = "home_care"
            apply_yes_no("sells:sweets", item, store["products"][15] == "1")
            apply_yes_no("sells:food", item, store["products"][16] == "1")
            apply_yes_no("sells:rice", item, store["products"][17] == "1")
            apply_yes_no("sells:alcohol", item, store["products"][18] == "1")
            apply_yes_no(Sells.TOBACCO, item, store["products"][19] == "1")

            apply_yes_no(PaymentMethods.CREDIT_CARDS, item, store["payments"][0] == "1")
            apply_yes_no(PaymentMethods.EDY, item, store["payments"][1] == "1")
            apply_yes_no(PaymentMethods.ID, item, store["payments"][2] == "1")
            apply_yes_no(PaymentMethods.QUICPAY, item, store["payments"][3] == "1")
            apply_yes_no(PaymentMethods.APPLE_PAY, item, store["payments"][4] == "1")
            apply_yes_no("payment:icsf", item, store["payments"][5] == "1")
            apply_yes_no("payment:icoca", item, store["payments"][6] == "1")
            apply_yes_no(PaymentMethods.UNIONPAY, item, store["payments"][7] == "1")
            apply_yes_no(PaymentMethods.ALIPAY, item, store["payments"][8] == "1")
            apply_yes_no(PaymentMethods.WECHAT, item, store["payments"][9] == "1")
            apply_yes_no(PaymentMethods.D_BARAI, item, store["payments"][10] == "1")
            apply_yes_no("payment:au_pay", item, store["payments"][11] == "1")
            apply_yes_no(PaymentMethods.WAON, item, store["payments"][12] == "1")
            apply_yes_no(PaymentMethods.PAYPAY, item, store["payments"][13] == "1")
            apply_yes_no(PaymentMethods.MERPAY, item, store["payments"][14] == "1")
            apply_yes_no(PaymentMethods.RAKUTEN_PAY, item, store["payments"][15] == "1")
            apply_yes_no("payment:quo_pay", item, store["payments"][16] == "1")

            item["website"] = f"https://www.matsukiyococokara-online.com/map?kid={store['id']}"

            if phone := store["phone_store"] or store["phone_dispensing"]:
                item["phone"] = f"+81 {phone}"
            if store["phone_dispensing"] is not None:
                item["extras"]["phone:pharmacy"] = f"+81 {store['phone_dispensing']}"
            if store["fax_dispensing"] is not None:
                item["extras"]["fax"] = f"+81 {store['fax_dispensing']}"

            if str("".join(filter(str.isdigit, str(store["parking_count"])))) in ("", "0"):
                pass
            elif "共用" in str(store["parking_count"]):
                item["extras"]["parking"] = "yes"
            else:
                item["extras"]["parking:capacity:standard"] = str(
                    "".join(filter(str.isdigit, str(store["parking_count"])))
                )

            try:
                item["branch"] = re.search(r"(?:\s)\b\S+$", str(store["name"])).group()
                del item["name"]
            except:
                pass

            item["extras"]["start_date"] = re.search(r"^\S*", str(store["publish_start"])).group()

            yield item, self.parse_hours(store, "dispensing")

    def parse_hours(self, store: dict, prefix: str) -> OpeningHours:
        oh = OpeningHours()
        for day, key in zip(DAYS, DAY_KEYS):
            for suffix in ("", "_2"):
                oh.add_range(
                    day,
                    store.get(f"{prefix}_open_time_{key}{suffix}"),
                    store.get(f"{prefix}_close_time_{key}{suffix}"),
                    time_format="%H:%M:%S",
                )
        return oh

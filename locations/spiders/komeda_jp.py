import re
from collections.abc import AsyncIterator, Iterable
from datetime import date, timedelta

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature

API = "https://eu.komeda.co.jp/v1/hp/shop"

# brand_type -> (brand, brand_wikidata, category). Overseas stores (8) are left out.
BRANDS = {
    1: ("コメダ珈琲店", "Q11302679", Categories.COFFEE_SHOP),
    2: ("おかげ庵", None, Categories.CAFE),
    5: ("KOMEDA is □", None, Categories.CAFE),
    6: ("BAKERY ADEMOK", None, Categories.SHOP_BAKERY),
    7: ("大餡吉日", None, Categories.SHOP_CONFECTIONERY),
    10: ("ジェリコ堂", None, Categories.SHOP_CONFECTIONERY),
    11: ("米屋の太郎", None, Categories.SHOP_CONFECTIONERY),
}

# "207-1" smoking option ids: all seats non-smoking, smoking booth, heated-tobacco room, smoking room, all seats smoking
SMOKING = {60: "no", 61: "isolated", 63: "isolated", 64: "isolated", 65: "isolated", 66: "yes"}


class KomedaJPSpider(Spider):
    name = "komeda_jp"
    allowed_domains = ["eu.komeda.co.jp"]

    async def start(self) -> AsyncIterator[Request]:
        for brand_type in BRANDS:
            yield Request(f"{API}?brand_type={brand_type}&all=true", callback=self.parse_list)

    def parse_list(self, response: Response) -> Iterable[Request]:
        for shop in response.json()["items"]:
            yield Request(f"{API}/{shop['id']}", callback=self.parse_shop, cb_kwargs={"ref": shop["id"]})

    def parse_shop(self, response: Response, ref: int) -> Iterable[Feature]:
        shop = response.json()["shop"]
        brand, wikidata, category = BRANDS[shop["brand_type"]]

        # Upcoming stores carry the opening date in the name, e.g. "弘前店　12/7　OPEN"
        branch = re.sub(r"\s+", " ", shop["name"]).strip()
        if m := re.search(r"\s*(\d{1,2})/(\d{1,2}) OPEN$", branch):
            if self.opens_later(int(m.group(1)), int(m.group(2))):
                return
            branch = branch[: m.start()]

        item = Feature(
            ref=ref,
            addr_full=shop["address"],
            postcode=shop["zip_code"],
            phone=shop["tel"],
            lat=shop["shop_latitude"],
            lon=shop["shop_longitude"],
            image=shop["shop_photo_url"],
            website=f"https://www.komeda.co.jp/shop/detail.html?id={ref}",
            brand=brand,
            brand_wikidata=wikidata,
        )
        # A few names start with the brand, e.g. "KOMEDA is □ 東銀座店" or "ジェリコ堂＆ADEMOK イオン一日橋店"
        label, _, rest = branch.partition(" ")
        if brand in label and label != brand and rest:
            item["name"], branch = label, rest
        else:
            branch = branch.removeprefix(brand)
        item["branch"] = branch.strip()

        start, end = shop["business_hours_start_time"], shop["business_hours_end_time"]
        closing_day = re.sub(r"\s|無休|なし", "", shop["regular_closing_day"] or "")
        if start and end and not closing_day:
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, start[:5], end[:5])

        apply_category(category, item)
        apply_yes_no(Extras.WIFI, item, shop["has_wifi"])
        apply_yes_no(Extras.TAKEAWAY, item, shop["has_takeout"])
        apply_yes_no(Extras.PARKING, item, shop["has_parking"])
        apply_yes_no(Extras.DELIVERY, item, bool(shop["shared_deliveries"]))

        details = {detail["id"]: detail["values"] for detail in shop["details"]}
        for value in details.get("207-1", []):
            item["extras"]["smoking"] = SMOKING[value]
        apply_yes_no(Extras.TOILETS_WHEELCHAIR, item, 58 in details.get("207-2", []))
        apply_yes_no(Extras.BABY_CHANGING_TABLE, item, 59 in details.get("207-2", []))
        apply_yes_no(PaymentMethods.CREDIT_CARDS, item, 20 in details.get("207-4", []))
        yield item

    @staticmethod
    def opens_later(month: int, day: int) -> bool:
        today = date.today()
        opening = date(today.year, month, day)
        if opening < today - timedelta(days=180):
            opening = opening.replace(year=today.year + 1)
        return opening > today

import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Sport, add_sport, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature

SPORTS_DEPO = {"brand": "スポーツデポ", "brand_wikidata": "Q11313050"}
GOLF5 = {"brand": "ゴルフ5"}
ALPEN_OUTDOORS = {"brand": "アルペンアウトドアーズ"}
ALPEN = {"brand": "アルペン", "brand_wikidata": "Q17192331"}


class AlpenJPSpider(Spider):
    name = "alpen_jp"
    item_attributes = {"operator": "アルペン", "operator_wikidata": "Q17192331"}
    start_urls = ["https://store.alpen-group.jp/Form/RealShop/ShopList.aspx"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for shop in response.css("li.shopDetail"):
            item = Feature()
            # Flagship stores append the building name, e.g. "（Alpen TOKYO新宿本店）"
            name = re.sub(r"（.+）$", "", shop.css(".realShopName::text").get()).strip()
            item["ref"] = shop.css("a.p-shop-item__button--detail::attr(href)").get().split("rsid=")[1]
            item["website"] = response.urljoin(shop.css("a.p-shop-item__button--detail::attr(href)").get())
            item["addr_full"] = shop.css(".p-shop-item__addr::text").get()
            item["phone"] = shop.css(".p-shop-item__phonenumber::text").get()
            item["lat"], item["lon"] = re.search(
                r"@(-?[\d.]+),(-?[\d.]+)", shop.css("a.p-shop-item__button--map::attr(href)").get()
            ).groups()

            if name.startswith("スポーツデポ"):
                item.update(SPORTS_DEPO)
                apply_category(Categories.SHOP_SPORTS, item)
            elif name.startswith("ゴルフ５"):
                item.update(GOLF5)
                name = name.replace("ゴルフ５", "ゴルフ5", 1)
                apply_category(Categories.SHOP_SPORTS, item)
                add_sport(Sport.GOLF, item)
            elif name.startswith("アルペンアウトドアーズ"):
                item.update(ALPEN_OUTDOORS)
                apply_category(Categories.SHOP_OUTDOOR, item)
            else:
                item.update(ALPEN)
                apply_category(Categories.SHOP_SPORTS, item)

            if name.startswith(item["brand"]) and name.endswith("店"):
                item["name"] = item["brand"]
                item["branch"] = name.removeprefix(item["brand"]).removesuffix("店")
            else:
                item["name"] = name

            if m := re.fullmatch(
                r"(\d{1,2}:\d{2})[~～](\d{1,2}:\d{2})",
                "".join(shop.css(".p-shop-item__openinghours::text").getall()).strip(),
            ):
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_days_range(DAYS, *m.groups())

            yield item

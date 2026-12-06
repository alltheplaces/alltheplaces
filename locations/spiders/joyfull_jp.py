import re
from collections.abc import AsyncIterator, Iterable
from datetime import date

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature

# Other formats of the chain, written before the branch name.
FORMATS = ["JOYFULL EXPRESS", "Joyfull kitchen"]


class JoyfullJPSpider(Spider):
    name = "joyfull_jp"
    item_attributes = {"brand": "ジョイフル", "brand_wikidata": "Q11310517"}
    allowed_domains = ["www.joyfull.co.jp"]

    async def start(self) -> AsyncIterator[Request]:
        for prefecture in range(1, 48):
            yield Request(f"https://www.joyfull.co.jp/shop?prefecture={prefecture}")

    def parse(self, response: Response) -> Iterable[Feature]:
        for shop in response.xpath("//a[@data-shop-item]"):
            # Upcoming stores carry the opening date in the name,
            # e.g. "Joyfull kitchen ゆめシティ店＜2026年12月15日オープン！＞"
            branch, _, notice = shop.xpath("@data-shop-name").get().partition("＜")
            if self.opens_later(notice):
                continue

            item = Feature()
            item["ref"] = shop.xpath("@id").get().removeprefix("shop_")
            item["website"] = shop.xpath("@href").get()
            for name in FORMATS:
                if branch.startswith(name):
                    item["name"] = name
                    branch = branch.removeprefix(name)
                    break
            item["branch"] = branch.strip()
            item["addr_full"] = shop.xpath("@data-shop-address").get()
            item["lat"] = shop.xpath("@data-latitude").get()
            item["lon"] = shop.xpath("@data-longitude").get()
            apply_category(Categories.RESTAURANT, item)
            yield item

    @staticmethod
    def opens_later(notice: str) -> bool:
        if "予定" in notice:
            return True
        if m := re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", notice):
            return date(*map(int, m.groups())) > date.today()
        return False

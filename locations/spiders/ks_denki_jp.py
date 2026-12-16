import re
from typing import Any, AsyncIterator, Iterable

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT


class KsDenkiJPSpider(PlaywrightSpider):
    name = "ks_denki_jp"
    item_attributes = {"brand": "ケーズデンキ", "brand_wikidata": "Q6322472"}
    # Akamai resets plain HTTP clients during the TLS handshake.
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {"USER_AGENT": BROWSER_DEFAULT}

    async def start(self) -> AsyncIterator[Request]:
        for code in range(1, 48):
            yield Request(f"https://www.ksdenki.co.jp/api/store-list?prefectureCode={code:02d}")

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        prefecture = response.url.split("=")[-1]
        for store in response.json():
            yield Request(
                f"https://www.ksdenki.co.jp/api/store-detail?prefectureCode={prefecture}&storeCode={store['cdStore']}",
                callback=self.parse_store,
                cb_kwargs={
                    "website": f"https://www.ksdenki.co.jp/store/detail/?prefectureCode={prefecture}&code={store['cdStore']}"
                },
            )

    def parse_store(self, response: Response, website: str) -> Iterable[Feature]:
        store = response.json()
        item = Feature(
            ref=store["cdStore"],
            branch=re.sub(r"(?<!本)店$", "", store["kjStore"]),
            addr_full=store["kjAddress"],
            postcode=store["cdPost"],
            state=store["kjPrefecture"],
            phone=store["cdTel"],
            lat=store["latitude"],
            lon=store["longitude"],
            website=website,
        )
        # Only the first line holds the usual hours, later lines are seasonal notices.
        if times := re.fullmatch(r"(\d+:\d+) ～ (\d+:\d+)", store["businessHour"].split("<br>")[0].strip()):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *times.groups())
        apply_category(Categories.SHOP_ELECTRONICS, item)
        yield item

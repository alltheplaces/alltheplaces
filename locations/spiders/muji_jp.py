import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_3_LETTERS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT

# MUJI BASE (D017) and MUJI room (D018) are accommodation, not shops.
ACCOMMODATION_TYPES = {"D017", "D018"}
# Names of other types include the format, e.g. ＭＵＪＩｃｏｍ or 無印良品５００.
BRANCH_NAME_TYPES = {"D011", "D014"}


class MujiJPSpider(JSONBlobSpider, PlaywrightSpider):
    name = "muji_jp"
    item_attributes = {"brand": "無印良品", "brand_wikidata": "Q708789"}
    start_urls = ["https://www.muji.com/jp/ja/special-feature/store-top/shop/assets/js/stores-detail.json"]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {"USER_AGENT": BROWSER_DEFAULT}

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        name = (item.get("name") or "").strip()
        store_type = feature.get("storeType", "")

        if store_type in ACCOMMODATION_TYPES:
            return

        item["website"] = f"https://www.muji.com/jp/ja/special-feature/store-top/shop/detail/?code={feature['code']}"
        item["opening_hours"] = self.parse_hours(feature)

        if store_type.startswith("D007") or "Ｃａｆｅ" in name:
            apply_category(Categories.CAFE, item)
        elif "キャンプ場" in name:
            apply_category(Categories.TOURISM_CAMP_SITE, item)
        else:
            apply_category(Categories.SHOP_VARIETY_STORE, item)
            if store_type in BRANCH_NAME_TYPES:
                item["branch"] = item.pop("name")

        yield item

    def parse_hours(self, feature: dict) -> OpeningHours:
        oh = OpeningHours()
        for day in DAYS_3_LETTERS:
            hours_match = re.search(r"(\d{1,2}:\d{2})\s*[~～]\s*(\d{1,2}:\d{2})", feature.get(f"hours{day}") or "")
            if hours_match is not None:
                oh.add_range(day, *hours_match.groups())
        return oh

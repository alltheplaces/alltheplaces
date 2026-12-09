import json
from typing import Iterable

from scrapy.http import TextResponse

from locations.camoufox_spider import CamoufoxSpider
from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.settings import DEFAULT_CAMOUFOX_SETTINGS

# One locale per market served by chanel.com; language variants of a market
# embed the same store list. China is served separately by chanel.cn.
MARKETS = [
    "ae-en",
    "al",
    "ar",
    "at",
    "au",
    "ba",
    "be-fr",
    "bg",
    "bh-en",
    "br",
    "ca-en",
    "ch-de",
    "cl",
    "cz",
    "de",
    "dk",
    "ee",
    "es",
    "fi",
    "fr",
    "gb",
    "gr",
    "hk-en",
    "hr",
    "hu",
    "id",
    "ie",
    "il-en",
    "in",
    "it",
    "jp",
    "kr",
    "kw-en",
    "lt",
    "lu-fr",
    "lv",
    "lx",
    "mx",
    "my",
    "nl",
    "no",
    "pa",
    "pe",
    "pl",
    "pt",
    "qa",
    "ro",
    "rs",
    "ru",
    "sa-en",
    "se",
    "sg",
    "si",
    "sk",
    "th",
    "tr",
    "tw",
    "us",
    "vn",
    "za",
]


class ChanelSpider(JSONBlobSpider, CamoufoxSpider):
    name = "chanel"
    item_attributes = {"brand": "Chanel", "brand_wikidata": "Q218115"}
    allowed_domains = ["chanel.com", "chanel.cn"]
    start_urls = [f"https://www.chanel.com/{market}/storelocator/" for market in MARKETS] + [
        "https://www.chanel.cn/cn/storelocator/"
    ]
    custom_settings = DEFAULT_CAMOUFOX_SETTINGS | {"CAMOUFOX_DEFAULT_NAVIGATION_TIMEOUT": 180 * 1000}
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        data = json.loads(response.xpath('//script[@id="__NEXT_DATA__"]/text()').get())
        stores = data["props"]["pageProps"]["data"]["storeLocator"]["stores"]
        return [store for store in stores if store["chanelBoutique"]]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if specs := feature["openingHoursSpecifications"]:
            oh = OpeningHours()
            for spec in specs:
                day = spec["dayOfWeek"].removeprefix("https://schema.org/")
                if spec["opens"][:8] == spec["closes"][:8] == "00:00:00":
                    oh.add_range(day, "00:00", "23:59", time_format="%H:%M")
                else:
                    oh.add_range(day, spec["opens"][:8], spec["closes"][:8], time_format="%H:%M:%S")
            item["opening_hours"] = oh

        apply_category(Categories.SHOP_CLOTHES, item)

        yield item

import re
import unicodedata
from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import DAYS, DAYS_JP, OpeningHours, day_range
from locations.items import Feature

# Longer names first, so that "マックスバリュエクスプレス" is not read as "マックスバリュ"
BANNERS = {
    "ピーコックストア": ("ピーコックストア", "PEACOCK STORE", "Q11331715"),
    "マックスバリュエクスプレス": ("マックスバリュエクスプレス", "マックスバリュ", "Q11340427"),
    "マックスバリュ": ("マックスバリュ", "マックスバリュ", "Q11340427"),
    "ダイエーグルメシティ": ("グルメシティ", "グルメシティ", "Q11300647"),
    "グルメシティ": ("グルメシティ", "グルメシティ", "Q11300647"),
    "ダイエー": ("ダイエー", "ダイエー", "Q11316644"),
    "イオンフードスタイル": ("イオンフードスタイル", "イオンフードスタイル", "Q11340442"),
    "フードスタイル": ("フードスタイル", "フードスタイル", None),
    "foodium": ("foodium", "foodium", "Q11334248"),
}


class AeonFoodStyleJPSpider(SitemapSpider):
    name = "aeon_food_style_jp"
    item_attributes = {"operator": "イオンフードスタイル", "operator_wikidata": "Q11340442"}
    sitemap_urls = ["https://aeonfoodstyle.com/wp-sitemap-posts-stores-1.xml"]

    def parse(self, response: Response) -> Iterable[Feature]:
        info = response.xpath('//div[@class="single-store__promo-content"]')
        item = Feature()
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1]
        item["website"] = response.url
        title = info.xpath('./h4[@class="single-store__promo-title"]/text()').get().strip()
        banner = next(banner for banner in BANNERS if title.startswith(banner))
        item["name"], item["brand"], item["brand_wikidata"] = BANNERS[banner]
        # Some Daiei stores have an Aeon Food Style section, e.g. "ダイエー市川店・イオンフードスタイル"
        item["branch"] = title.removeprefix(banner).removesuffix("・イオンフードスタイル")
        postcode, item["addr_full"] = (
            info.xpath('./p[@class="single-store__promo-desc"]/text()').get().split(maxsplit=1)
        )
        item["postcode"] = postcode.removeprefix("〒")
        item["phone"] = info.xpath('./a[@class="single-store__promo-tel"]/text()').get()

        # The first block is the food floor; later blocks are other floors, counters and notes,
        # unless the blocks are for days of the week, e.g. "月～土" and "日・祝".
        oh = OpeningHours()
        for block in info.xpath('.//div[@class="single-store__promo-time__conts"]'):
            heading = unicodedata.normalize("NFKC", block.xpath('./p[@class="hours_title"]/text()').get(""))
            text = unicodedata.normalize("NFKC", " ".join(block.xpath('./p[@class="hours_cont"]/text()').getall()))
            if m := re.fullmatch(r"\s*(.)~(.)\s*", heading):
                days = day_range(DAYS_JP[m.group(1)], DAYS_JP[m.group(2)])
            elif heading.strip() and all(c in DAYS_JP or c in "・祝" for c in heading.strip()):
                days = [DAYS_JP[c] for c in heading if c in DAYS_JP]
            elif oh.day_hours:
                break
            else:
                days = DAYS
            if "24時間" in text:
                oh.add_days_range(days, "00:00", "23:59")
            elif m := re.search(r"(\d+:\d+)\s*[~〜]\s*(\d+:\d+)", text):
                oh.add_days_range(days, *m.groups())
        item["opening_hours"] = oh

        extract_google_position(item, response)
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

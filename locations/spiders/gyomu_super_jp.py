import re
from collections.abc import AsyncIterator, Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, Sells, apply_category, apply_yes_no
from locations.google_url import extract_google_position
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.name_suggestion_index import NSI
from locations.pipelines.apply_nsi_categories import ApplyNSICategoriesPipeline

HOURS_RE = re.compile(r"(\d{1,2})[:：](\d{2})\s*[～〜~\-]\s*(\d{1,2})[:：](\d{2})")
# Card icons, keyed by image file name (the alt text has typos such as "MASATER")
PAYMENT_ICONS = {
    "img/detail_visa.png": PaymentMethods.VISA,
    "img/detail_master.png": PaymentMethods.MASTER_CARD,
    "img/detail_jcb.png": PaymentMethods.JCB,
}


class GyomuSuperJPSpider(Spider):
    name = "gyomu_super_jp"
    item_attributes = {"brand": "業務スーパー", "brand_wikidata": "Q105687460"}
    allowed_domains = ["www.gyomusuper.jp"]

    async def start(self) -> AsyncIterator[Request]:
        for pref_id in range(1, 48):
            yield Request(f"https://www.gyomusuper.jp/shop/list.php?pref_id={pref_id}", callback=self.parse_list)

    def parse_list(self, response: Response) -> Iterable[Request]:
        for href in response.xpath('//a[contains(@href, "detail.php?sh_id=")]/@href').getall():
            yield response.follow(href, callback=self.parse_store)

    def parse_store(self, response: Response) -> Iterable[Feature]:
        fields = {
            info.xpath('normalize-space(p[@class="shop_info_midashi"])').get(): info.xpath("p[2]")
            for info in response.xpath('//div[@id="shop_list"]/div[contains(@class, "shop_info")]')
        }
        item = Feature()
        item["ref"] = response.url.split("sh_id=")[1]
        item["website"] = response.url
        item["branch"] = response.xpath('//div[@class="bread_cramb"]/text()[last()]').get().strip(" >　")
        kana = response.xpath('//div[@class="tboxright"]/p[@class="left"]/ruby/rt/text()').get()
        if item["branch"].startswith("ユーパレット"):
            # NSI limits this entry to Nagano, but the items carry no prefecture to match it by
            nsi_entry = next(e for e in NSI().iter_nsi("Q105687460") if e["id"] == "youpalette-7ef8c9")
            ApplyNSICategoriesPipeline.apply_nsi_tags(nsi_entry, item)
            item["branch"] = item["branch"].removeprefix("ユーパレット")
            kana = kana.removeprefix("ユーパレット")
        item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(kana)
        item["postcode"] = fields["住所"].xpath("text()").get().strip().removeprefix("〒")
        item["addr_full"] = fields["住所"].xpath("ruby/text()").get()
        item["phone"] = fields["TEL"].xpath("normalize-space()").get()
        extract_google_position(item, response)

        hours_text = fields["営業時間"].xpath("normalize-space()").get()
        if hours_text == "24H":
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
        elif m := HOURS_RE.search(hours_text):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, f"{m.group(1)}:{m.group(2)}", f"{m.group(3)}:{m.group(4)}")

        apply_yes_no(Extras.PARKING, item, fields["駐車場"].xpath("normalize-space()").get() == "有")
        apply_yes_no(Sells.ALCOHOL, item, bool(response.xpath('//ul[contains(@class, "info_icon")]//img[@alt="酒"]')))
        icons = response.xpath('//div[contains(@class, "shop_info_credit")]//img/@src').getall()
        for icon, payment in PAYMENT_ICONS.items():
            apply_yes_no(payment, item, icon in icons)

        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

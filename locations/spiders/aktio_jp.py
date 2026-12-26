import re
from collections.abc import Iterable

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_JP, OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines

HOURS_RE = re.compile(r"営業時間\s*([月火水木金土日])[～〜~]([月火水木金土日])\s*(\d{1,2}:\d{2})[～〜~](\d{1,2}:\d{2})")


class AktioJPSpider(Spider):
    name = "aktio_jp"
    item_attributes = {"brand": "アクティオ", "brand_wikidata": "Q11283003", "name": "アクティオ"}
    allowed_domains = ["www.aktio.co.jp"]
    start_urls = ["https://www.aktio.co.jp/network/all_spots.json"]

    def parse(self, response: TextResponse) -> Iterable[Request]:
        for spot in response.json():
            # Group companies are listed on separate brand websites.
            if spot["icon"] == "グループ会社":
                continue
            # RS南九州センター and RS南九州営業所 share one detail page.
            yield response.follow(spot["url"], callback=self.parse_store, cb_kwargs={"spot": spot}, dont_filter=True)

    def parse_store(self, response: TextResponse, spot: dict[str, str]) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = spot["id"]
        item["branch"] = spot["name"]
        item["lat"] = spot["lat"]
        item["lon"] = spot["lng"]
        item["postcode"] = spot["zip"]
        item["addr_full"] = merge_address_lines([spot["address"], spot["address2"]])
        item["state"] = response.xpath('//span[@id="addressRegion"]/text()').get()
        item["phone"] = spot["tel"]
        item["website"] = response.url

        lines = response.xpath('//dt[normalize-space()="備考"]/following-sibling::dd[1]/text()').getall()
        oh = OpeningHours()
        for line in lines:
            if m := HOURS_RE.search(line):
                start = DAYS.index(sanitise_day(m[1], DAYS_JP))
                end = DAYS.index(sanitise_day(m[2], DAYS_JP))
                oh.add_days_range(DAYS[start : end + 1], m[3], m[4])
        if oh:
            closed_line = next((line for line in lines if line.startswith("休日")), "")
            for day_char in set(closed_line) & set("月火水木金土日"):
                if sanitise_day(day_char, DAYS_JP) not in oh.day_hours and not any(
                    f"{day_char}曜" in line for line in lines
                ):
                    oh.set_closed(sanitise_day(day_char, DAYS_JP))
            item["opening_hours"] = oh

        apply_category(Categories.SHOP_PLANT_HIRE, item)
        yield item

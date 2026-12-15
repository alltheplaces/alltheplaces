import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Request, Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS_JP, OpeningHours, sanitise_day
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser


class GyuKakuJPSpider(Spider):
    name = "gyu_kaku_jp"
    item_attributes = {"brand": "牛角", "brand_wikidata": "Q139802243"}
    allowed_domains = ["map.reins.co.jp"]
    start_urls = ["https://map.reins.co.jp/gyukaku/all"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        urls = dict.fromkeys(response.css('a[href*="/gyukaku/detail/"]::attr(href)').getall())
        yield from response.follow_all(list(urls), callback=self.parse_store)

    def parse_store(self, response: Response) -> Iterable[Feature]:
        ld = LinkedDataParser.find_linked_data(response, "LocalBusiness")
        if not ld:
            return
        item = LinkedDataParser.parse_ld(ld)
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1]
        item["website"] = response.url

        raw_name = ld.get("name") or ""
        branch = re.sub(r"^牛角[\s\u3000]+", "", raw_name)
        item["name"] = "牛角"
        if branch:
            item["branch"] = branch if branch.endswith("本店") else re.sub(r"支?店$", "", branch)

        apply_category(Categories.RESTAURANT, item)
        apply_category({"cuisine": "yakiniku"}, item)

        item["opening_hours"] = self.parse_opening_hours(response)

        services = {s.strip() for s in response.css("div.service__item__name ::text").getall() if s.strip()}
        if "おむつ交換台あり" in services:
            apply_yes_no(Extras.BABY_CHANGING_TABLE, item, True)
        if "授乳スペースあり" in services:
            item["extras"]["baby_feeding"] = "room"

        takeout_delivery = {
            s.strip() for s in response.css("div.takeout-delivery__item__name ::text").getall() if s.strip()
        }
        if "テイクアウト" in takeout_delivery:
            apply_yes_no(Extras.TAKEAWAY, item, True)
        if takeout_delivery & {"Uber Eats", "出前館"}:
            apply_yes_no(Extras.DELIVERY, item, True)

        menus = [s.strip() for s in response.css("div.menu__item__name ::text").getall() if s.strip()]
        if any("ランチ" in menu for menu in menus):
            apply_yes_no(Extras.LUNCH, item, True)

        yield item

    @staticmethod
    def parse_opening_hours(response: Response) -> OpeningHours:
        oh = OpeningHours()
        for line in response.css("div.business-hour__detail span ::text").getall():
            text = re.sub(r"[\s\u3000]+", " ", line).strip()
            match = re.match(r"^\d{4}/\d{2}/\d{2}\s+(\S+)\s+(.+)$", text)
            if not match:
                continue
            day = sanitise_day(match.group(1), DAYS_JP)
            if not day:
                continue
            hours_text = match.group(2).strip()
            if "休業" in hours_text or "定休日" in hours_text:
                oh.set_closed(day)
                continue
            for open_time, close_time in re.findall(r"(\d{1,2}:\d{2})\s*[～~-]\s*(\d{1,2}:\d{2})", hours_text):
                oh.add_range(day, open_time, close_time)
        return oh

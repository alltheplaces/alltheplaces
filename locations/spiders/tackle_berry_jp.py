import re
import unicodedata
from typing import Iterable

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class TackleBerryJPSpider(CrawlSpider):
    name = "tackle_berry_jp"
    item_attributes = {"brand": "タックルベリー", "brand_wikidata": "Q11316144"}
    start_urls = ["https://www.tackleberry.co.jp/shop-list/"]
    rules = [Rule(LinkExtractor(allow=r"/shop-detail/\d+/?$"), callback="parse")]

    def parse(self, response: Response) -> Iterable[Feature]:
        def cell(header: str) -> list[str]:
            return response.xpath(f'//th[starts-with(text(), "{header}")]/following-sibling::td[1]/text()').getall()

        branch, *branch_en = cell("店舗名")
        # "＠ベリーネット店" is the online shop.
        if branch.startswith("＠"):
            return
        item = Feature()
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[1]
        item["website"] = response.url
        # New shops carry an opening date, e.g. "四国中央店【2026年7月27日オープン】".
        item["branch"] = re.sub(r"【.*】", "", branch)
        if branch_en:
            item["extras"]["branch:en"] = branch_en[0].strip("（）")
        postcode, address, *_ = cell("店舗住所")
        item["postcode"] = postcode.removeprefix("〒")
        item["addr_full"] = address
        if phone := cell("TEL"):
            item["phone"] = phone[0].split("/")[0]
        item["lat"], item["lon"] = (
            response.xpath('//div[@class="shopMap"]/iframe/@src').get().split("&q=")[1].split(",")
        )

        hours = unicodedata.normalize("NFKC", cell("営業時間")[0])
        if len(times := re.findall(r"(\d{1,2}:\d{2})~(\d{1,2}:\d{2})", hours)) == 1:
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *times[0])
        yield item
